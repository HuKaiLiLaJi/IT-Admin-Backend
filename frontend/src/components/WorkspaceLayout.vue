<template>
  <div class="workspace" :class="{ expanded }">
    <aside class="ws-rail">
      <img :src="mark" alt="SOLAX" class="ws-logo" @click="router.push('/workspace')">
      <span class="ws-expand" :title="expanded ? '收起' : '展开'" @click="expanded = !expanded">
        <chevron-right-icon :class="{ flipped: expanded }" />
      </span>
      <span class="ws-rail-item plain" title="搜索" @click="router.push('/workspace')"><search-icon /><span class="ws-rail-text">搜索</span></span>
      <span
        v-for="item in railItems" :key="item.key" class="ws-rail-item" :class="{ active: route.meta.rail === item.key }"
        :title="item.label" @click="router.push(item.path)"
      >
        <component :is="item.icon" /><span class="ws-rail-text">{{ item.label }}</span>
      </span>
      <span class="ws-apps" title="应用" @click="soon('应用中心')">
        <i v-for="color in appDots" :key="color" :style="{ background: color }" />
      </span>
    </aside>
    <section class="ws-body">
      <header class="ws-header">
        <span class="ws-title">服务工作台</span>
        <span class="ws-portal" @click="router.push('/home')"><home-icon />服务门户</span>
        <span class="tool" title="搜索" @click="router.push('/workspace')"><search-icon /></span>
        <span class="tools-divider" />
        <header-tools area="workspace" />
      </header>
      <page-tabs :list="tabs.workspace" :home="{ path: '/workspace', label: '首页', icon: Briefcase }" />
      <div class="ws-content">
        <router-view :key="route.fullPath" />
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ChartBarIcon, ChevronRightIcon, DownloadIcon, HomeIcon, SearchIcon } from "tdesign-icons-vue-next";
import { hasRole, soon, tabs } from "../session.js";
import mark from "../assets/logo-mark.png";
import HeaderTools from "./HeaderTools.vue";
import PageTabs from "./PageTabs.vue";
import Briefcase from "./BriefcaseIcon.vue";

const route = useRoute();
const router = useRouter();
const expanded = ref(false);
const appDots = ["#f5a623", "#2b6cf6", "#20b183", "#8e56f5", "#f2637b", "#3aa6f5", "#2b6cf6", "#f5a623", "#20b183"];
const railItems = computed(() => [
  { key: "home", label: "服务\n工作台", path: "/workspace", icon: Briefcase },
  ...(hasRole("manager") ? [
    { key: "statistics", label: "评价统计", path: "/workspace/statistics", icon: ChartBarIcon },
    { key: "export", label: "工单导出", path: "/workspace/export", icon: DownloadIcon },
  ] : []),
]);

watch(() => route.path, () => {
  const kind = route.meta.tab;
  if (!kind || tabs.workspace.some((tab) => tab.path === route.path)) return;
  tabs.workspace.push(kind === "ticket" ? { path: route.path, ticket: route.params.id, label: "" } : { path: route.path, label: kind });
}, { immediate: true });
</script>
