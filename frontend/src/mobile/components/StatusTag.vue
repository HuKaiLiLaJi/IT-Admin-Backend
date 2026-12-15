<template>
  <span class="m-tag" :class="status">{{ names[status] || status }}</span>
</template>

<script setup>
defineProps({ status: { type: String, required: true } });
// The legacy mobile tags read "新建" for both waiting states; the detail tells them apart.
const names = {
  pending_assignment: "新建", pending_acceptance: "新建", in_progress: "处理中",
  awaiting_confirmation: "已解决", closed: "已关闭", cancelled: "已取消",
};
</script>
