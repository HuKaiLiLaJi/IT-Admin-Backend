<template>
  <div class="ticket-center">
    <page-tabs :list="tabs.portal" :home="{ path: '/tickets', label: '列表', icon: HomeFilledIcon }" />
    <div v-show="!route.params.id" class="ticket-center-body">
      <ticket-list
        ref="list" detail-base="/tickets" :initial-view="route.query.view === 'todo' ? 'todo' : 'all'"
        :initial-query="typeof route.query.q === 'string' ? route.query.q : ''"
      />
    </div>
    <ticket-detail-view v-if="route.params.id" :key="route.params.id" mode="portal" />
  </div>
</template>

<script setup>
import { watch, ref } from "vue";
import { useRoute } from "vue-router";
import { HomeFilledIcon } from "tdesign-icons-vue-next";
import { tabs } from "../session.js";
import PageTabs from "../components/PageTabs.vue";
import TicketList from "../components/TicketList.vue";
import TicketDetailView from "./TicketDetailView.vue";

const route = useRoute();
const list = ref();

watch(() => route.params.id, (id, previous) => {
  if (id && !tabs.portal.some((tab) => tab.ticket === id)) tabs.portal.push({ path: route.path, ticket: id, label: "" });
  // Returning to the list shows changes made on a detail tab.
  if (!id && previous) list.value?.refresh();
}, { immediate: true });
</script>
