<template>
  <div class="side-page knowledge">
    <aside class="side-menu tree">
      <div class="side-menu-item active"><home-filled-icon />主页</div>
      <div class="side-menu-item" @click="soon('共享知识')"><caret-right-small-icon class="tree-caret" /><book-open-icon />共享知识</div>
      <div class="side-menu-item"><caret-down-small-icon class="tree-caret" /><user-circle-icon />我的知识</div>
      <div v-for="[label, icon] in mine" :key="label" class="side-menu-item child" @click="soon(`我的知识·${label}`)"><component :is="icon" />{{ label }}</div>
      <div class="side-menu-item" @click="soon('我的收藏')"><star-icon />我的收藏</div>
      <div class="side-menu-item" @click="soon('我的订阅')"><bookmark-icon />我的订阅</div>
    </aside>
    <section class="side-page-main">
      <div class="board-toolbar">
        <t-input class="knowledge-search" placeholder="搜索" @enter="soon('知识搜索')"><template #prefix-icon><search-icon /></template></t-input>
        <span class="toolbar-spacer" />
        <t-button theme="primary" @click="soon('新建知识')"><template #icon><scan-icon /></template>新建</t-button>
        <t-button variant="outline" @click="soon('上传知识')"><template #icon><upload-icon /></template>上传</t-button>
      </div>
      <div class="knowledge-title">最近浏览</div>
      <empty-box small text="知识中心暂未开放" />
      <div class="knowledge-columns">
        <div><div class="knowledge-title">最新知识</div><div class="knowledge-panel"><empty-box small /></div></div>
        <div><div class="knowledge-title">最热知识</div><div class="knowledge-panel"><empty-box small /></div></div>
      </div>
    </section>
  </div>
</template>

<script setup>
import {
  AppIcon, BookOpenIcon, BookmarkIcon, CaretDownSmallIcon, CaretRightSmallIcon, FileIcon, HomeFilledIcon, RollbackIcon, ScanIcon,
  SearchIcon, SendIcon, StarIcon, TimeIcon, UploadIcon, UserCircleIcon,
} from "tdesign-icons-vue-next";
import { soon } from "../session.js";
import EmptyBox from "../components/EmptyBox.vue";

const mine = [["全部", AppIcon], ["已发布", SendIcon], ["发布中", TimeIcon], ["草稿", FileIcon], ["已下线", RollbackIcon]];
</script>
