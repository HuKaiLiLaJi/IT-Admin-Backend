<template>
  <div class="empty-box" :class="{ small }">
    <svg viewBox="0 0 120 100" class="empty-art" aria-hidden="true">
      <circle cx="60" cy="52" r="40" fill="#eef3fd" />
      <circle cx="22" cy="18" r="2" fill="#2b6cf6" /><circle cx="104" cy="12" r="2" fill="#2b6cf6" />
      <circle cx="108" cy="40" r="1.5" fill="#9fc0fb" /><circle cx="14" cy="34" r="1.5" fill="#9fc0fb" />
      <path d="M34 50 L60 40 L86 50 L86 78 L60 88 L34 78 Z" fill="#dbe6fb" />
      <path d="M34 50 L60 60 L86 50 L60 40 Z" fill="#f4f7fe" />
      <path d="M60 60 L60 88 L86 78 L86 50 Z" fill="#c4d6f8" />
      <rect x="40" y="60" width="14" height="4" rx="1" fill="#2b6cf6" opacity=".55" />
      <rect x="40" y="67" width="10" height="3" rx="1" fill="#2b6cf6" opacity=".35" />
      <line x1="28" y1="90" x2="92" y2="90" stroke="#dfe5ef" stroke-width="1.5" />
    </svg>
    <div class="empty-text">{{ text }}</div>
    <slot />
  </div>
</template>

<script setup>
defineProps({ text: { type: String, default: "暂无数据" }, small: Boolean });
</script>
