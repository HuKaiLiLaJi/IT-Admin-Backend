<template>
  <LoginCard ui="web" :landing="landing" :notify="(kind, text) => MessagePlugin[kind](text)" />
</template>

<script setup>
import { MessagePlugin } from "tdesign-vue-next";
import LoginCard from "../components/LoginCard.vue";
import { landing } from "../router.js";
</script>
