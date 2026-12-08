<template>
  <div class="login-page">
    <div class="login-panel">
      <img :src="logo" alt="SOLAX" class="login-logo">
      <h1 class="login-title">IT服务平台</h1>
      <p class="login-subtitle">艾罗能源 · IT 支持与行政服务</p>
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
        <t-tab-panel value="test" label="测试账号">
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
import { clearSession, resetIntake, session } from "../session.js";
import { landing } from "../router.js";
import logo from "../assets/logo-solax.png";

const router = useRouter();
const route = useRoute();
const mode = ref("employee");
const busy = ref(false);
const passwordless = ref(true);
const accounts = ref([]);
const testAccount = ref();
const employee = reactive({ username: "", password: "" });

onMounted(async () => {
  try {
    passwordless.value = (await api("/api/v1/auth/login-options")).employee_passwordless;
    accounts.value = (await api("/api/v1/auth/test-accounts")).items;
  } catch (error) {
    MessagePlugin.error(error.message);
  }
});

async function login(credentials) {
  busy.value = true;
  try {
    const result = await api("/api/v1/auth/login", { method: "POST", body: credentials });
    session.token = result.access_token;
    await loadSession();
    if (result.profile_warning) MessagePlugin.warning(result.profile_warning);
    resetIntake();
    router.replace(typeof route.query.redirect === "string" ? route.query.redirect : landing());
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
