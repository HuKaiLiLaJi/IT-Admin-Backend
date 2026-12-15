<template>
  <div class="m-white" style="min-height: 100vh">
    <div class="m-search m-search-row">
      <div class="m-search-box">
        <van-icon name="search" />
        <input ref="input" v-model="word" type="search" enterkeyhint="search" placeholder="请输入你所关心的内容以获得帮助" @keyup.enter="search" @search="search">
      </div>
      <span class="m-link" @click="router.back()">取消</span>
    </div>
    <van-tabs v-model:active="tab" :line-width="56">
      <van-tab v-for="[key, label] in tabs" :key="key" :name="key" :title="label" />
    </van-tabs>
    <template v-if="searched">
      <div v-if="['all', 'catalog'].includes(tab) && serviceHit" class="m-service" @click="router.push('/create')">
        <span class="m-service-icon"><van-icon name="records-o" /></span>
        <div><strong>IT服务提报</strong><small>服务目录</small></div>
      </div>
      <div v-if="['all', 'tickets'].includes(tab)" class="m-cards" style="background: var(--m-page); padding-top: 8px">
        <ticket-card v-for="ticket in tickets" :key="ticket.id" :ticket="ticket" />
      </div>
      <van-empty v-if="!shownCount" image-size="100" description="没有找到相关内容" />
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { showFailToast } from "vant";
import { api } from "../../api.js";
import TicketCard from "../components/TicketCard.vue";

const router = useRouter();
const tabs = [["all", "全部"], ["catalog", "服务目录"], ["knowledge", "知识中心"], ["tickets", "服务单"]];
const tab = ref("all");
const word = ref("");
const input = ref();
const searched = ref(false);
const tickets = ref([]);
const serviceHit = ref(false);
const shownCount = computed(() => ({
  all: tickets.value.length + (serviceHit.value ? 1 : 0), catalog: serviceHit.value ? 1 : 0, knowledge: 0, tickets: tickets.value.length,
}[tab.value]));

onMounted(() => input.value?.focus());

async function search() {
  const q = word.value.trim();
  if (!q) return;
  input.value?.blur();
  serviceHit.value = "IT服务提报".includes(q) || q.includes("IT服务");
  try {
    tickets.value = (await api(`/api/v1/tickets?q=${encodeURIComponent(q)}&limit=50`)).items;
  } catch (error) {
    tickets.value = [];
    showFailToast(error.message);
  }
  searched.value = true;
}
</script>
