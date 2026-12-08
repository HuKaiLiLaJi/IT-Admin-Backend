<template>
  <div class="service-cards" :class="{ list: !grid }">
    <div v-for="item in items" :key="item.path" class="service-card" @click="router.push(item.path)">
      <span class="service-icon">
        <svg viewBox="0 0 40 40" aria-hidden="true">
          <rect x="9" y="7" width="18" height="25" rx="3" fill="#2b6cf6" />
          <rect x="22" y="15" width="9" height="18" rx="2" fill="#3ec6f2" />
          <rect x="13" y="13" width="9" height="2.6" rx="1.3" fill="#fff" />
          <rect x="13" y="19" width="6" height="2.6" rx="1.3" fill="#fff" />
        </svg>
      </span>
      <div class="service-text"><div class="service-name">{{ item.name }}</div><div class="service-desc">{{ item.desc }}</div></div>
    </div>
  </div>
</template>

<script>
export const serviceItems = [{ name: "IT服务提报", desc: "IT服务提报", path: "/catalog/it-service" }];
</script>

<script setup>
import { useRouter } from "vue-router";

defineProps({ items: { type: Array, required: true }, grid: { type: Boolean, default: true } });
const router = useRouter();
</script>
