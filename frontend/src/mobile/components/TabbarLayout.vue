<template>
  <div class="m-tabbed">
    <router-view />
    <nav class="m-tabbar">
      <router-link v-for="item in left" :key="item.tab" :to="item.to" class="m-tabbar-item" :class="{ active: route.meta.tab === item.tab }">
        <van-icon :name="route.meta.tab === item.tab ? item.active : item.icon" />{{ item.label }}
      </router-link>
      <router-link to="/create" class="m-tabbar-plus" aria-label="新建"><span><i><van-icon name="plus" /></i></span></router-link>
      <router-link v-for="item in right" :key="item.tab" :to="item.to" class="m-tabbar-item" :class="{ active: route.meta.tab === item.tab }">
        <van-icon :name="route.meta.tab === item.tab ? item.active : item.icon" />{{ item.label }}
        <i v-if="item.tab === 'messages' && unreadCount" class="m-dot" />
      </router-link>
    </nav>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted } from "vue";
import { useRoute } from "vue-router";
import { loadInbox, unreadCount } from "../../messages.js";

const route = useRoute();
const left = [
  { tab: "home", to: "/home", label: "首页", icon: "wap-home-o", active: "wap-home" },
  { tab: "tickets", to: "/tickets", label: "工单", icon: "orders-o", active: "orders-o" },
];
const right = [
  { tab: "messages", to: "/messages", label: "消息", icon: "chat-o", active: "chat" },
  { tab: "me", to: "/me", label: "我的", icon: "user-circle-o", active: "user-circle-o" },
];

let timer;
onMounted(() => {
  loadInbox();
  timer = setInterval(loadInbox, 60000);
});
onBeforeUnmount(() => clearInterval(timer));
</script>

<style scoped>
a { text-decoration: none; }
</style>
