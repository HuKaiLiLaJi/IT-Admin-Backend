<template>
  <LoginCard ui="m" :landing="() => '/home'" :notify="(kind, text) => (kind === 'error' ? showFailToast : showToast)(text)" />
</template>

<script setup>
import { showFailToast, showToast } from "vant";
import LoginCard from "../../components/LoginCard.vue";
</script>
