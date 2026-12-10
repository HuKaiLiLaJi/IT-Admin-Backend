<template>
  <div class="login-page">
    <div class="login-panel">
      <img :src="logo" alt="SOLAX" class="login-logo">
      <h1 class="login-title">IT服务平台</h1>
      <p class="login-subtitle">艾罗能源 · IT 支持与行政服务</p>
      <template v-if="wecom">
        <t-button theme="primary" size="large" block :loading="redirecting" :disabled="busy" @click="startWecom">企业微信登录</t-button>
        <div class="field-hint login-hint">{{ inWecom ? "将使用当前企业微信身份登录。" : "使用企业微信扫码登录。" }}</div>
        <t-divider class="login-divider">其他登录方式</t-divider>
      </template>
      <t-tabs v-model="mode" class="login-tabs">
        <t-tab-panel value="employee" label="工号登录">
          <t-form :data="employee" label-align="top" class="login-form" @submit="loginEmployee">
            <t-form-item label="工号" name="username">
              <t-input v-model="employee.username" size="large" :maxlength="64" placeholder="请输入工号" clearable />
            </t-form-item>
            <t-form-item v-if="!passwordless" label="密码" name="password">
              <t-input v-model="employee.password" size="large" type="password" :maxlength="256" placeholder="请输入密码" />
            </t-form-item>
            <t-button theme="primary" size="large" type="submit" block :loading="busy">登录</t-button>
            <div class="field-hint login-hint">
              {{ passwordless ? "测试阶段输入工号即可登录，首次登录会自动读取人员资料。" : "使用员工账号和密码登录。" }}
            </div>
          </t-form>
        </t-tab-panel>
        <t-tab-panel v-if="testAccounts" value="test" label="测试账号">
          <t-form label-align="top" class="login-form" @submit="loginTest">
            <t-form-item label="测试身份">
              <t-select v-model="testAccount" size="large" :placeholder="accounts.length ? '请选择' : '暂无可用测试账号'" filterable>
                <t-option v-for="account in accounts" :key="account.username" :value="account.username" :label="`${account.display_name}（${account.username}）`" />
              </t-select>
            </t-form-item>
            <t-button theme="primary" size="large" type="submit" block :loading="busy" :disabled="!testAccount">进入</t-button>
          </t-form>
        </t-tab-panel>
      </t-tabs>
    </div>
    <div class="login-footer">内部系统 · 仅限授权人员使用</div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { MessagePlugin } from "tdesign-vue-next";
import { api, loadSession } from "../api.js";
import { clearSession, resetIntake, setToken } from "../session.js";
import { landing } from "../router.js";
import logo from "../assets/logo-solax.png";

const router = useRouter();
const route = useRoute();
const mode = ref("employee");
const busy = ref(false);
const passwordless = ref(true);
const testAccounts = ref(true);
const wecom = ref(false);
const redirecting = ref(false);
const accounts = ref([]);
const testAccount = ref();
const employee = reactive({ username: "", password: "" });
const inWecom = /wxwork/i.test(navigator.userAgent);
// The page to open after a WeCom round trip, which leaves this page entirely.
const REDIRECT_KEY = "it-admin-login-redirect";

async function loadOptions() {
  const options = await api("/api/v1/auth/login-options");
  passwordless.value = options.employee_passwordless;
  testAccounts.value = options.test_accounts;
  wecom.value = options.wecom;
  if (!testAccounts.value && mode.value === "test") mode.value = "employee";
  if (testAccounts.value) accounts.value = (await api("/api/v1/auth/test-accounts")).items;
}

onMounted(async () => {
  const ticket = route.query.wecom_ticket;
  if (typeof ticket === "string" && ticket && (await exchangeTicket(ticket))) return;
  try {
    await loadOptions();
    // Inside the WeCom client sign in silently, unless the user just signed out or WeCom refused.
    if (wecom.value && inWecom && !route.query.signed_out && !route.query.wecom) startWecom();
  } catch (error) {
    MessagePlugin.error(error.message);
  }
});

function startWecom() {
  redirecting.value = true;
  try {
    const target = route.query.redirect;
    if (typeof target === "string") sessionStorage.setItem(REDIRECT_KEY, target);
    else sessionStorage.removeItem(REDIRECT_KEY);
  } catch {
    // Without storage the user lands on the default page.
  }
  window.location.assign(`/api/v1/auth/wecom/start?mode=${inWecom ? "oauth" : "qr"}`);
}

function savedRedirect() {
  try {
    const target = sessionStorage.getItem(REDIRECT_KEY);
    sessionStorage.removeItem(REDIRECT_KEY);
    return target;
  } catch {
    return null;
  }
}

async function finish(result, target) {
  setToken(result.access_token);
  await loadSession();
  if (result.profile_warning) MessagePlugin.warning(result.profile_warning);
  resetIntake();
  router.replace(typeof target === "string" && target.startsWith("/") ? target : landing());
}

async function exchangeTicket(ticket) {
  busy.value = true;
  try {
    await finish(await api("/api/v1/auth/wecom/exchange", { method: "POST", body: { ticket } }), savedRedirect());
    return true;
  } catch (error) {
    clearSession();
    MessagePlugin.error(error.status === 401 ? "企业微信登录已过期，请重新登录" : error.message);
    // Drop the spent ticket from the address and keep the page from redirecting to WeCom again.
    await router.replace({ path: "/login", query: { wecom: "failed" } });
    return false;
  } finally {
    busy.value = false;
  }
}

async function login(credentials) {
  busy.value = true;
  try {
    await finish(await api("/api/v1/auth/login", { method: "POST", body: credentials }), route.query.redirect);
  } catch (error) {
    clearSession();
    MessagePlugin.error(error.status === 401 ? "账号不存在、已停用或凭证错误" : error.message);
  } finally {
    busy.value = false;
  }
}

function loginEmployee({ validateResult }) {
  if (validateResult !== true) return;
  const username = employee.username.trim();
  if (!username) return MessagePlugin.warning("请输入工号");
  if (!passwordless.value && !employee.password) return MessagePlugin.warning("请输入密码");
  login(passwordless.value ? { username } : { username, password: employee.password });
}

function loginTest() {
  if (testAccount.value) login({ username: testAccount.value });
}
</script>
