<template>
  <span class="status-tag" :class="`status-${status}`">{{ statusNames[status] || status }}</span>
</template>

<script setup>
import { statusNames } from "../labels.js";

defineProps({ status: { type: String, required: true } });
</script>
