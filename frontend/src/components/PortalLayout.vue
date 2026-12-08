<template>
  <div class="portal">
    <header class="portal-header">
      <img :src="logo" alt="SOLAX" class="portal-logo" @click="router.push('/home')">
      <nav class="portal-nav">
        <router-link v-for="[key, label, path] in navItems" :key="key" :to="path" class="portal-nav-item" :class="{ active: route.meta.nav === key }">
          {{ label }}
        </router-link>
      </nav>
      <header-tools area="portal" />
    </header>
    <main class="portal-main">
      <router-view :key="route.meta.nav === 'tickets' ? 'tickets' : route.fullPath" />
    </main>
    <robot-fab />
  </div>
</template>

<script setup>
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import { isStaff } from "../session.js";
import logo from "../assets/logo-solax.png";
import HeaderTools from "./HeaderTools.vue";
import RobotFab from "./RobotFab.vue";

const route = useRoute();
const router = useRouter();
const navItems = computed(() => [
  ["home", "首页", "/home"], ["catalog", "服务目录", "/catalog/common"], ["tickets", "工单中心", "/tickets"],
  ...(isStaff() ? [["workspace", "运维中心", "/workspace"]] : []), ["knowledge", "知识中心", "/knowledge"],
]);
</script>
