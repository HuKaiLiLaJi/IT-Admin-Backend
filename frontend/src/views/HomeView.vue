<template>
  <div class="home">
    <section class="hero">
      <svg class="hero-art" viewBox="0 0 1920 373" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
        <path d="M70 0 C 120 120, 20 220, -20 290" stroke="#f08a6c" stroke-width="4" fill="none" />
        <path d="M-10 60 C 70 140, 80 230, 30 300" stroke="#3d8bff" stroke-width="3" fill="none" opacity=".8" />
        <g fill="#4d8dff" opacity=".55">
          <circle v-for="dot in dots" :key="dot.join()" :cx="dot[0]" :cy="dot[1]" r="4" />
        </g>
        <g>
          <circle v-for="dot in accentDots" :key="dot.join()" :cx="dot[0]" :cy="dot[1]" r="4.5" :fill="dot[2]" />
        </g>
        <path d="M1660 22 l20 18 l20 -18 l20 18 l20 -18 l20 18 l20 -18 l20 18 l20 -18 M1660 50 l20 18 l20 -18 l20 18 l20 -18 l20 18 l20 -18 l20 18 l20 -18"
          stroke="#ff8f78" stroke-width="3.5" fill="none" />
        <circle cx="1710" cy="172" r="33" stroke="#1f7bff" stroke-width="12" fill="none" />
        <path v-for="radius in [230, 290, 350, 410]" :key="radius" :d="`M ${1990 - radius} 373 A ${radius} ${radius} 0 0 1 1990 ${373 - radius}`"
          stroke="#4aa2ff" stroke-width="3" fill="none" opacity=".75" />
      </svg>
      <h1 class="hero-title">我们能帮你什么吗?</h1>
      <div class="hero-search">
        <search-icon class="hero-search-icon" />
        <input v-model="keyword" placeholder="请输入你所关心的内容以获得帮助" @keyup.enter="searchTickets">
      </div>
    </section>
    <section class="service-board">
      <aside class="service-board-side"><span class="service-board-cat">IT服务 <chevron-down-icon /></span></aside>
      <div class="service-board-main">
        <div class="board-toolbar">
          <t-input v-model="serviceWord" class="board-search" placeholder="请输入关键词查找服务类别, 服务项及描述" clearable>
            <template #prefix-icon><search-icon /></template>
          </t-input>
          <span class="view-toggle">
            <span class="square-btn" :class="{ active: grid }" @click="grid = true"><view-module-icon /></span>
            <span class="square-btn" :class="{ active: !grid }" @click="grid = false"><view-list-icon /></span>
          </span>
        </div>
        <div class="board-title">IT服务（{{ services.length }}）</div>
        <service-cards :items="services" :grid="grid" />
      </div>
    </section>
    <section class="recommend-board">
      <div class="recommend-board-title">推荐服务项</div>
      <div class="recommend-board-bar">
        <span v-for="[key, label] in recommendTabs" :key="key" class="recommend-board-tab" :class="{ active: recommendTab === key }" @click="recommendTab = key">{{ label }}</span>
        <t-input v-model="recommendWord" class="recommend-board-search" placeholder="搜索" clearable>
          <template #prefix-icon><search-icon /></template>
        </t-input>
      </div>
      <service-cards v-if="recommendTab === 'recommend'" :items="recommended" class="recommend-cards" />
      <empty-box v-else text="暂无收藏的服务项" />
    </section>
  </div>
</template>

<script setup>
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import { ChevronDownIcon, SearchIcon, ViewListIcon, ViewModuleIcon } from "tdesign-icons-vue-next";
import ServiceCards, { serviceItems } from "../components/ServiceCards.vue";
import EmptyBox from "../components/EmptyBox.vue";
import { isStaff } from "../session.js";

const router = useRouter();
const keyword = ref("");
const serviceWord = ref("");
const grid = ref(true);
const recommendTabs = [["recommend", "推荐服务"], ["favorites", "我收藏的"]];
const recommendTab = ref("recommend");
const recommendWord = ref("");
const dots = [];
for (let row = 0; row < 4; row += 1) for (let col = 0; col < 6 - row; col += 1) dots.push([20 + col * 24, 14 + row * 24]);
for (let row = 0; row < 5; row += 1) for (let col = 0; col < 3 + row; col += 1) dots.push([1900 - col * 22, 12 + row * 22]);
const accentDots = [];
for (let col = 0; col < 7; col += 1) {
  for (const [row, count] of [[0, 7], [1, 7], [2, 5], [3, 5]]) {
    if (col < count) accentDots.push([130 + col * 37.5, 209 + row * 36, (col + row) % 3 === 0 ? "#ff8f78" : "#4d8dff"]);
  }
}
// Not a service to request, so only the main board offers it. Staff start from the tickets waiting on them.
const ticketCenter = { name: "工单中心", desc: "查看我提交和待我处理的工单", path: isStaff() ? "/tickets?view=todo" : "/tickets" };
const services = computed(() => [...serviceItems, ticketCenter].filter((item) => !serviceWord.value.trim() || `${item.name}${item.desc}`.includes(serviceWord.value.trim())));

const recommended = computed(() => serviceItems.filter((item) => !recommendWord.value.trim() || `${item.name}${item.desc}`.includes(recommendWord.value.trim())));

function searchTickets() {
  const q = keyword.value.trim();
  router.push(q ? { path: "/tickets", query: { q } } : "/tickets");
}
</script>
