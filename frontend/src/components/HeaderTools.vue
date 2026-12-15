<template>
  <div class="header-tools">
    <span class="org"><building-1-filled-icon class="org-icon" />艾罗能源</span>
    <span class="tools-divider" />
    <span v-if="staff" class="tool" title="设置" @click="soon('个人设置')"><setting-1-icon /></span>
    <span class="tool" title="日程" @click="soon('日程')"><calendar-icon /></span>
    <span class="tool" title="消息中心" @click="messagesOpen = true">
      <notification-icon />
      <span v-if="unreadCount" class="tool-badge">{{ unreadCount > 99 ? "99+" : unreadCount }}</span>
    </span>
    <span class="tool" title="帮助" @click="soon('帮助中心')"><help-circle-icon /></span>
    <t-dropdown :options="accountOptions" trigger="click" placement="bottom-right" @click="onAccount">
      <span class="avatar" :style="{ background: '#8e56f5' }" :title="session.user.display_name">{{ session.user.display_name.slice(0, 1) }}</span>
    </t-dropdown>
    <message-center :visible="messagesOpen" @close="messagesOpen = false" />
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { MessagePlugin } from "tdesign-vue-next";
import { Building1FilledIcon, CalendarIcon, HelpCircleIcon, NotificationIcon, Setting1Icon } from "tdesign-icons-vue-next";
import { api, loadSession } from "../api.js";
import { chooseUi, clearSession, isStaff, session, soon } from "../session.js";
import { loadInbox, unreadCount } from "../messages.js";
import { roleNames } from "../labels.js";
import MessageCenter from "./MessageCenter.vue";

const props = defineProps({ area: { type: String, default: "portal" } });
const router = useRouter();
const messagesOpen = ref(false);
const staff = computed(() => isStaff());
const accountOptions = computed(() => [
  { content: `${session.user.display_name} · ${session.user.roles.map((role) => roleNames[role] || role).join("、")}`, value: "me", disabled: true },
  ...(staff.value ? [props.area === "portal" ? { content: "进入服务工作台", value: "/workspace" } : { content: "返回服务门户", value: "/home" }] : []),
  ...(session.user.iam_profile?.refresh_available ? [{ content: "更新本人资料", value: "refresh" }] : []),
  { content: "切换到手机版", value: "mobile" },
  { content: "退出登录", value: "logout" },
]);

let timer;
onMounted(() => {
  loadInbox();
  timer = setInterval(loadInbox, 60000);
});
onBeforeUnmount(() => clearInterval(timer));

async function onAccount({ value }) {
  try {
    if (value.startsWith("/")) {
      router.push(value);
    } else if (value === "refresh") {
      await api("/api/v1/me/profile/refresh", { method: "POST" });
      await loadSession();
      MessagePlugin.success("本人资料已更新");
    } else if (value === "mobile") {
      // Same origin and tab, so the sign-in carries over; the mobile pages accept the desktop routes.
      chooseUi("m");
      window.location.assign(`/m/${window.location.hash}`);
    } else if (value === "logout") {
      await api("/api/v1/auth/logout", { method: "POST" });
      clearSession();
      // signed_out keeps the login page from signing straight back in inside the WeCom client.
      router.replace({ path: "/login", query: { signed_out: "1" } });
    }
  } catch (error) {
    MessagePlugin.error(error.message);
  }
}
</script>
