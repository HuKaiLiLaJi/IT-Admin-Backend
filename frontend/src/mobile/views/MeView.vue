<template>
  <div>
    <div class="m-me-card">
      <h2>{{ user.display_name }}</h2>
      <div class="m-me-id">{{ user.username }}</div>
      <div v-if="user.email" class="m-me-line"><van-icon name="envelop-o" />{{ user.email }}</div>
      <div v-if="user.department" class="m-me-line"><van-icon name="hotel-o" />{{ user.department }}</div>
      <div class="m-me-roles"><span v-for="role in user.roles" :key="role">{{ roleNames[role] || role }}</span></div>
      <span class="m-me-avatar" :style="{ background: avatarColor(user.display_name) }">{{ user.display_name.slice(0, 1) }}</span>
    </div>
    <van-cell-group>
      <van-cell title="切换语言" icon="exchange" is-link @click="soon('切换语言')" />
      <van-cell title="帮助中心" icon="question-o" is-link @click="soon('帮助中心')" />
      <van-cell title="修改密码" icon="lock" is-link @click="soon('修改密码')" />
      <van-cell v-if="user.iam_profile?.refresh_available" title="更新本人资料" icon="replay" is-link @click="refresh" />
      <van-cell title="切换到电脑版" icon="desktop-o" is-link @click="toDesktop" />
    </van-cell-group>
    <div class="m-logout" @click="logout">退出登录</div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { useRouter } from "vue-router";
import { showFailToast, showSuccessToast } from "vant";
import { api, loadSession } from "../../api.js";
import { chooseUi, clearSession, session, soon } from "../../session.js";
import { avatarColor, roleNames } from "../../labels.js";

const router = useRouter();
const user = computed(() => session.user);

async function refresh() {
  try {
    await api("/api/v1/me/profile/refresh", { method: "POST" });
    await loadSession();
    showSuccessToast("本人资料已更新");
  } catch (error) {
    showFailToast(error.message);
  }
}

function toDesktop() {
  // Remembered for this browser, so "/" keeps showing the desktop pages; the sign-in carries over in this tab.
  chooseUi("web");
  window.location.assign("/#/");
}

async function logout() {
  try {
    await api("/api/v1/auth/logout", { method: "POST" });
  } catch {
    // The session is dropped locally either way.
  }
  clearSession();
  // signed_out keeps the login page from signing straight back in inside the WeCom client.
  router.replace({ path: "/login", query: { signed_out: "1" } });
}
</script>
