<template>
  <LoginCard ui="m" :notify="(kind, text) => (kind === 'error' ? showFailToast : showToast)(text)" />
</template>

<script setup>
import { showFailToast, showToast } from "vant";
import LoginCard from "../../components/LoginCard.vue";
</script>
