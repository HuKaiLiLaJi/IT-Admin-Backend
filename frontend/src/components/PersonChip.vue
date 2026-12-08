<template>
  <span class="person-chip"><span class="mini-avatar" :style="{ background: avatarColor(name) }">{{ (name || "?").slice(0, 1) }}</span>{{ name }}</span>
</template>

<script setup>
import { avatarColor } from "../labels.js";

defineProps({ name: { type: String, default: "" } });
</script>
