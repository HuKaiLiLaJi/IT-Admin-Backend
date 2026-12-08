<template>
  <t-config-provider :global-config="globalConfig">
    <router-view />
  </t-config-provider>
</template>

<script setup>
import zhConfig from "tdesign-vue-next/es/locale/zh_CN";

const globalConfig = zhConfig;
</script>
