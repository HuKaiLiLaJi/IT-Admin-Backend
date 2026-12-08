<template>
  <div class="side-page">
    <aside class="side-menu">
      <div class="side-menu-title">服务目录</div>
      <router-link v-for="[key, label, icon] in menu" :key="key" :to="`/catalog/${key}`" class="side-menu-item" :class="{ active: section === key }">
        <component :is="icon" />{{ label }}
      </router-link>
    </aside>
    <section class="side-page-main">
      <div class="board-toolbar">
        <t-input v-model="word" class="board-search" placeholder="请搜索服务目录，目录类别，服务项及描述" clearable>
          <template #prefix-icon><search-icon /></template>
        </t-input>
        <t-date-range-picker v-if="section === 'drafts'" class="draft-range" :placeholder="['保存时间 从', '至']" />
        <span class="view-toggle">
          <span class="square-btn" :class="{ active: grid }" @click="grid = true"><view-module-icon /></span>
          <span class="square-btn" :class="{ active: !grid }" @click="grid = false"><view-list-icon /></span>
        </span>
      </div>
      <div class="board-title">
        <template v-if="section === 'common'">我常用的服务项（{{ services.length }}）</template>
        <template v-else-if="section === 'drafts'">草稿箱</template>
        <template v-else>我收藏的服务项</template>
        <t-button v-if="section === 'drafts'" theme="primary" class="board-title-btn" @click="soon('草稿箱')">
          <template #icon><clear-icon /></template>一键清空
        </t-button>
      </div>
      <service-cards v-if="section === 'common'" :items="services" :grid="grid" />
    </section>
  </div>
</template>

<script setup>
import { computed, ref } from "vue";
import { useRoute } from "vue-router";
import { AppIcon, ClearIcon, SearchIcon, StarIcon, ViewListIcon, ViewModuleIcon, FileIcon } from "tdesign-icons-vue-next";
import { soon } from "../session.js";
import ServiceCards, { serviceItems } from "../components/ServiceCards.vue";

const route = useRoute();
const section = computed(() => route.params.section);
const word = ref("");
const grid = ref(true);
const menu = [["common", "我常用的", AppIcon], ["drafts", "草稿箱", FileIcon], ["favorites", "我的收藏", StarIcon]];
const services = computed(() => serviceItems.filter((item) => !word.value.trim() || `${item.name}${item.desc}`.includes(word.value.trim())));
</script>
