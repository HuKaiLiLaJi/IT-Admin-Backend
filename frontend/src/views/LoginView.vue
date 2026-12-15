<template>
  <LoginCard ui="web" :notify="(kind, text) => MessagePlugin[kind](text)" />
</template>

<script setup>
import { MessagePlugin } from "tdesign-vue-next";
import LoginCard from "../components/LoginCard.vue";
</script>
