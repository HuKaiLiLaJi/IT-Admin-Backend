<template>
  <div class="m-white">
    <div class="m-search"><div class="m-search-box"><van-icon name="search" /><input v-model="word" placeholder="搜索服务项"></div></div>
    <van-tabs v-model:active="tab" shrink :line-width="30">
      <van-tab v-for="[key, label] in tabs" :key="key" :name="key" :title="label" />
    </van-tabs>
    <div class="m-chips"><span class="m-chip" @click="soon('服务项分类')">全部服务项<van-icon name="arrow-down" /></span></div>
    <template v-if="shown">
      <div class="m-service" @click="router.push('/create')">
        <span class="m-service-icon"><van-icon name="records-o" /></span>
        <div><strong>IT服务提报</strong><small>IT服务提报</small></div>
      </div>
      <div class="m-end">— 没有更多内容了 —</div>
    </template>
    <van-empty v-else image-size="100" :description="tab === 'drafts' ? '暂无草稿' : '暂无服务项'" />
  </div>
</template>

<script setup>
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import { soon } from "../../session.js";

// The legacy catalog holds the one IT service; favourites and drafts are not kept by this system.
const router = useRouter();
const tabs = [["all", "全部"], ["favorites", "我常用的"], ["drafts", "草稿箱"], ["it", "IT服务"]];
const tab = ref("all");
const word = ref("");
const shown = computed(() => ["all", "it"].includes(tab.value) && (!word.value.trim() || "IT服务提报".includes(word.value.trim())));
</script>
