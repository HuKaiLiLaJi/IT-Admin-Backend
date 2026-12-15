<template>
  <div>
    <div class="m-search" style="padding-bottom: 0"><div class="m-search-box" @click="soon('知识搜索')"><van-icon name="search" /><span>搜索知识</span></div></div>
    <div class="m-grid4">
      <div v-for="[label, icon] in entries" :key="label" @click="soon(label)"><span class="m-entry-icon"><van-icon :name="icon" /></span>{{ label }}</div>
    </div>
    <div class="m-caption">最近浏览</div>
    <div class="m-white"><van-empty image-size="100" description="知识中心暂未开放" /></div>
  </div>
</template>

<script setup>
import { soon } from "../../session.js";

// Kept as an entry from the legacy platform; this system has no knowledge base yet.
const entries = [["知识空间", "apps-o"], ["收藏", "star-o"], ["最热知识", "fire-o"], ["最新知识", "notes-o"]];
</script>
