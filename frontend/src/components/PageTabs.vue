<template>
  <div class="page-tabs">
    <div class="page-tab" :class="{ active: route.path === home.path }" @click="router.push(home.path)">
      <component :is="home.icon" class="page-tab-icon" />{{ home.label }}
    </div>
    <div
      v-for="tab in list" :key="tab.path" class="page-tab" :class="{ active: route.path === tab.path }"
      :title="tab.label" @click="router.push(tab.path)"
    >
      <file-icon v-if="tab.ticket" class="page-tab-icon ticket" />
      <span class="page-tab-label"><span>{{ tab.ticket || tab.label }}</span><span v-if="tab.ticket" class="page-tab-sub"> {{ tab.label }}</span></span>
      <close-icon class="page-tab-close" @click.stop="close(tab)" />
    </div>
  </div>
</template>

<script setup>
import { useRoute, useRouter } from "vue-router";
import { CloseIcon, FileIcon } from "tdesign-icons-vue-next";

// list items: { path, label, ticket? } — ticket tabs show the number followed by the faded title.
const props = defineProps({ list: { type: Array, required: true }, home: { type: Object, required: true } });
const route = useRoute();
const router = useRouter();

function close(tab) {
  const index = props.list.indexOf(tab);
  props.list.splice(index, 1);
  if (route.path === tab.path) router.push(props.list[Math.min(index, props.list.length - 1)]?.path || props.home.path);
}
</script>
