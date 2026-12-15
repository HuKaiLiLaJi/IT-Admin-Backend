<template>
  <div class="login-page">
    <div class="login-card">
      <img :src="logo" alt="SOLAX POWER" class="login-logo">
      <h1 class="login-title">IT服务平台</h1>
      <div class="login-tab"><span>{{ accountMode ? "账号登录" : inWecom ? "企业微信登录" : "扫码登录" }}</span></div>

      <div v-if="!ready || busy" class="login-state">{{ busy ? "正在登录…" : "加载中…" }}</div>

      <form v-else-if="accountMode" class="login-form" @submit.prevent="loginEmployee">
        <input v-model="username" class="login-input" maxlength="64" placeholder="请输入工号" aria-label="工号" autocomplete="username">
        <input
          v-if="!options.employee_passwordless" v-model="password" class="login-input" type="password" maxlength="256"
          placeholder="请输入密码" aria-label="密码" autocomplete="current-password"
        >
        <button class="login-button" type="submit">登 录</button>
        <select v-if="accounts.length" class="login-input" aria-label="测试账号" @change="login({ username: $event.target.value })">
          <option value="">选择测试账号登录</option>
          <option v-for="item in accounts" :key="item.username" :value="item.username">{{ item.display_name }}（{{ item.username }}）</option>
        </select>
      </form>

      <!-- The WeCom client signs in by redirect; a QR code on its own screen could not be scanned. -->
      <div v-else-if="inWecom || panelFailed" class="login-form">
        <button class="login-button" type="button" :disabled="redirecting" @click="startWecom">
          {{ redirecting ? "正在跳转…" : inWecom ? "使用当前身份登录" : "打开企业微信扫码页" }}
        </button>
      </div>

      <template v-else>
        <div ref="panelHost" class="login-panel" />
        <div class="login-toolbar">
          <span>{{ ui === "m" ? "企业微信内打开可自动登录" : "" }}</span>
          <a href="#" @click.prevent="startWecom">二维码无法显示？</a>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api, loadSession } from "../api.js";
import { clearSession, resetIntake, setToken } from "../session.js";
import logo from "../assets/login-logo.jpg";

// One card for the desktop ("web") and mobile ("m") pages, as on the legacy platform. `landing` returns the
// default page after signing in; `notify(kind, text)` shows a message with the page's own component library.
const props = defineProps({
  ui: { type: String, required: true },
  landing: { type: Function, required: true },
  notify: { type: Function, required: true },
});

const router = useRouter();
const route = useRoute();
const options = ref({});
const accounts = ref([]);
const ready = ref(false);
const busy = ref(false);
const redirecting = ref(false);
const panelFailed = ref(false);
const username = ref("");
const password = ref("");
const panelHost = ref();
const inWecom = /wxwork/i.test(navigator.userAgent);
// Scanning is the only offered way in. Accounts remain for servers without WeCom (local development)
// and, at #/login?account=1, for the debug account.
const accountMode = computed(() => !options.value.wecom || Boolean(route.query.account));
// The page to open after a WeCom round trip, which leaves this page entirely.
const REDIRECT_KEY = "it-admin-login-redirect";
let panel = null;
let panelTimer = 0;

onMounted(async () => {
  const ticket = route.query.wecom_ticket;
  if (typeof ticket === "string" && ticket && (await exchangeTicket(ticket))) return;
  try {
    options.value = await api("/api/v1/auth/login-options");
    if (options.value.test_accounts) accounts.value = (await api("/api/v1/auth/test-accounts")).items;
    ready.value = true;
    // Inside the WeCom client sign in silently, unless the user just signed out or WeCom refused.
    if (inWecom && !accountMode.value && !route.query.signed_out && !route.query.wecom) startWecom();
  } catch (error) {
    props.notify("error", error.message);
  }
});
onBeforeUnmount(closePanel);
// The host element exists only while the QR code is the visible way in.
watch(panelHost, (host) => (host ? openPanel() : closePanel()));

function closePanel() {
  clearTimeout(panelTimer);
  panel?.unmount();
  panel = null;
}

async function openPanel() {
  closePanel();
  try {
    const [{ createWWLoginPanel }, { params, expires_in: seconds }] = await Promise.all([
      import("@wecom/jssdk"), api(`/api/v1/auth/wecom/panel${props.ui === "m" ? "?ui=m" : ""}`),
    ]);
    if (!panelHost.value) return;
    panel = createWWLoginPanel({
      el: panelHost.value,
      params,
      onLoginSuccess({ code }) {
        saveRedirect();
        busy.value = true;
        const target = new URL(params.redirect_uri);
        target.search = new URLSearchParams({ code, state: params.state });
        window.location.assign(target);
      },
      onLoginFail: (error) => props.notify("error", error?.errMsg || "企业微信登录失败，请重试"),
    });
    // The server forgets the attempt after a while; renew it before a late scan would be refused.
    panelTimer = setTimeout(openPanel, (seconds - 60) * 1000);
  } catch (error) {
    panelFailed.value = true;
    props.notify("error", error.message);
  }
}

function saveRedirect() {
  try {
    const target = route.query.redirect;
    if (typeof target === "string") sessionStorage.setItem(REDIRECT_KEY, target);
    else sessionStorage.removeItem(REDIRECT_KEY);
  } catch {
    // Without storage the user lands on the default page.
  }
}

function startWecom() {
  redirecting.value = true;
  saveRedirect();
  // ui=m brings the round trip back to the mobile pages, also from a desktop browser.
  window.location.assign(`/api/v1/auth/wecom/start?mode=${inWecom ? "oauth" : "qr"}${props.ui === "m" ? "&ui=m" : ""}`);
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
  if (result.profile_warning) props.notify("warning", result.profile_warning);
  resetIntake();
  router.replace(typeof target === "string" && target.startsWith("/") ? target : props.landing());
}

async function exchangeTicket(ticket) {
  busy.value = true;
  try {
    await finish(await api("/api/v1/auth/wecom/exchange", { method: "POST", body: { ticket } }), savedRedirect());
    return true;
  } catch (error) {
    clearSession();
    props.notify("error", error.status === 401 ? "企业微信登录已过期，请重新登录" : error.message);
    // Drop the spent ticket from the address and keep the page from redirecting to WeCom again.
    await router.replace({ path: "/login", query: { wecom: "failed" } });
    return false;
  } finally {
    busy.value = false;
  }
}

async function login(credentials) {
  if (!credentials.username) return;
  busy.value = true;
  try {
    await finish(await api("/api/v1/auth/login", { method: "POST", body: credentials }), route.query.redirect);
  } catch (error) {
    clearSession();
    props.notify("error", error.status === 401 ? "账号不存在、已停用或凭证错误" : error.message);
  } finally {
    busy.value = false;
  }
}

function loginEmployee() {
  const name = username.value.trim();
  if (!name) return props.notify("warning", "请输入工号");
  if (options.value.employee_passwordless) return login({ username: name });
  if (!password.value) return props.notify("warning", "请输入密码");
  login({ username: name, password: password.value });
}
</script>

<style>
/* Measured on the legacy sign-in page (网页截图/样式采集/L01、L02a, 移动端样式采集/ML01): fixed px on both page sets. */
.login-page { min-height: 100vh; padding: 50px 12px; box-sizing: border-box; background: #cfe6f2 url("../assets/login-background.jpg") center / cover; color: #2c3e50; font-size: 14px; line-height: 22px; }
.login-card { max-width: 400px; min-height: 520px; margin: 0 auto; padding: 20px 0; box-sizing: border-box; border-radius: 5px; background: rgba(255, 255, 255, .9); box-shadow: 0 5px 20px 0 rgba(57, 106, 200, .3); }
.login-logo { display: block; width: 50px; margin: 10px auto; mix-blend-mode: multiply; }
.login-title { margin: 0; padding: 10px 0; text-align: center; font-size: 20px; line-height: 31.4px; font-weight: 700; color: #1e60dd; }
.login-tab { display: flex; justify-content: center; margin-bottom: 16px; border-bottom: 1px solid #f0f0f0; }
.login-tab span { margin-bottom: -1px; padding: 16px 0 14px; border-bottom: 2px solid #1e60dd; font-size: 16px; line-height: 25px; color: #1e60dd; }
.login-state { padding: 120px 0; text-align: center; color: rgba(0, 0, 0, .45); }
/* The WeCom panel is 320 × 380; on narrower cards its blank margins are cut evenly. */
.login-panel { display: flex; justify-content: center; height: 380px; overflow: hidden; }
.login-panel iframe { flex: none; border: 0; }
.login-toolbar { display: flex; justify-content: space-between; gap: 8px; padding: 16px 20px 0; color: rgba(0, 0, 0, .45); }
.login-toolbar a { color: #1e60dd; text-decoration: none; white-space: nowrap; }
.login-form { display: flex; flex-direction: column; gap: 24px; padding: 30px; }
.login-input { width: 100%; height: 40px; padding: 0 11px; box-sizing: border-box; border: 1px solid #d9d9d9; border-radius: 2px; background: #fff; color: rgba(0, 0, 0, .85); font: inherit; font-size: 16px; }
.login-input::placeholder { color: #bfbfbf; }
.login-input:focus { outline: 0; border-color: #4685eb; box-shadow: 0 0 0 2px rgba(30, 96, 221, .2); }
.login-button { height: 40px; border: 0; border-radius: 2px; background: #1e60dd; color: #fff; font: inherit; font-size: 16px; cursor: pointer; }
.login-button:hover { background: #4685eb; }
.login-button:disabled { opacity: .6; cursor: default; }
</style>
