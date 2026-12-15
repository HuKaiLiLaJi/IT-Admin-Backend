<template>
  <div class="m-login">
    <img :src="logo" class="m-login-logo" alt="SolaX">
    <div class="m-login-title">IT服务平台</div>

    <template v-if="wecom">
      <van-button type="primary" block round :loading="redirecting || busy" loading-text="正在登录…" @click="startWecom">企业微信登录</van-button>
      <van-divider class="m-login-divider">或使用账号登录</van-divider>
    </template>

    <van-form @submit="loginEmployee">
      <van-cell-group inset>
        <van-field v-model="employee.username" label="工号" placeholder="请输入工号" autocomplete="username" />
        <van-field
          v-if="!passwordless" v-model="employee.password" type="password" label="密码" placeholder="请输入密码"
          autocomplete="current-password"
        />
      </van-cell-group>
      <div class="m-login-gap" />
      <van-button :type="wecom ? 'default' : 'primary'" block round native-type="submit" :loading="busy && !redirecting">登录</van-button>
    </van-form>

    <template v-if="testAccounts && accounts.length">
      <van-divider class="m-login-divider">测试账号</van-divider>
      <van-cell-group inset>
        <van-cell title="选择测试账号登录" is-link @click="showAccounts = true" />
      </van-cell-group>
      <van-action-sheet v-model:show="showAccounts" :actions="accountActions" cancel-text="取消" @select="(item) => login({ username: item.username })" />
    </template>

    <div class="m-login-tip">在企业微信中打开会自动登录</div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { showFailToast, showToast } from "vant";
import { api, loadSession } from "../../api.js";
import { clearSession, resetIntake, setToken } from "../../session.js";
import logo from "../../assets/logo-solax.png";

const router = useRouter();
const route = useRoute();
const busy = ref(false);
const redirecting = ref(false);
const passwordless = ref(true);
const testAccounts = ref(false);
const wecom = ref(false);
const accounts = ref([]);
const showAccounts = ref(false);
const employee = reactive({ username: "", password: "" });
const inWecom = /wxwork/i.test(navigator.userAgent);
// Shared with the desktop login page: the page to open after the WeCom round trip.
const REDIRECT_KEY = "it-admin-login-redirect";
const accountActions = computed(() => accounts.value.map((item) => ({ name: `${item.display_name}（${item.username}）`, username: item.username })));

onMounted(async () => {
  const ticket = route.query.wecom_ticket;
  if (typeof ticket === "string" && ticket && (await exchangeTicket(ticket))) return;
  try {
    const options = await api("/api/v1/auth/login-options");
    passwordless.value = options.employee_passwordless;
    testAccounts.value = options.test_accounts;
    wecom.value = options.wecom;
    if (testAccounts.value) accounts.value = (await api("/api/v1/auth/test-accounts")).items;
    // Inside the WeCom client sign in silently, unless the user just signed out or WeCom refused.
    if (wecom.value && inWecom && !route.query.signed_out && !route.query.wecom) startWecom();
  } catch (error) {
    showFailToast(error.message);
  }
});

function startWecom() {
  redirecting.value = true;
  try {
    const target = route.query.redirect;
    if (typeof target === "string") sessionStorage.setItem(REDIRECT_KEY, target);
    else sessionStorage.removeItem(REDIRECT_KEY);
  } catch {
    // Without storage the user lands on the home page.
  }
  // ui=m brings the round trip back to these pages, also from a desktop browser.
  window.location.assign(`/api/v1/auth/wecom/start?mode=${inWecom ? "oauth" : "qr"}&ui=m`);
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
  if (result.profile_warning) showToast(result.profile_warning);
  resetIntake();
  router.replace(typeof target === "string" && target.startsWith("/") ? target : "/home");
}

async function exchangeTicket(ticket) {
  busy.value = true;
  try {
    await finish(await api("/api/v1/auth/wecom/exchange", { method: "POST", body: { ticket } }), savedRedirect());
    return true;
  } catch (error) {
    clearSession();
    showFailToast(error.status === 401 ? "企业微信登录已过期，请重新登录" : error.message);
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
    showFailToast(error.status === 401 ? "账号不存在、已停用或凭证错误" : error.message);
  } finally {
    busy.value = false;
  }
}

function loginEmployee() {
  const username = employee.username.trim();
  if (!username) return showToast("请输入工号");
  if (!passwordless.value && !employee.password) return showToast("请输入密码");
  login(passwordless.value ? { username } : { username, password: employee.password });
}
</script>
