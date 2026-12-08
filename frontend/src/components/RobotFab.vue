<template>
  <button type="button" class="robot-fab" title="智能问答" @click="soon('智能问答（由机器人负责人对接）')">
    <svg viewBox="0 0 48 48" aria-hidden="true">
      <circle cx="24" cy="26" r="13" fill="#fff" opacity=".95" />
      <rect x="15" y="21" width="18" height="11" rx="5.5" fill="#2b6cf6" />
      <circle cx="20.5" cy="26.5" r="1.8" fill="#fff" /><circle cx="27.5" cy="26.5" r="1.8" fill="#fff" />
      <line x1="24" y1="9" x2="24" y2="13" stroke="#fff" stroke-width="2" stroke-linecap="round" />
      <circle cx="24" cy="8" r="2" fill="#fff" />
      <path d="M9 26 a3 3 0 0 1 3-3 M39 26 a3 3 0 0 0-3-3" stroke="#fff" stroke-width="2.4" fill="none" stroke-linecap="round" />
    </svg>
  </button>
</template>

<script setup>
import { soon } from "../session.js";
</script>
