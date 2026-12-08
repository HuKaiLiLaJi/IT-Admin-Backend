<template>
  <div class="ws-home">
    <ticket-list detail-base="/workspace/tickets" initial-view="todo" />
  </div>
</template>

<script setup>
import TicketList from "../components/TicketList.vue";
</script>
