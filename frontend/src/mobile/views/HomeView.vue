<template>
  <div>
    <div class="m-home-head">
      <div class="m-search-box pill" @click="router.push('/search')"><van-icon name="search" /><span>请输入你所关心的内容以获得帮助</span></div>
      <div class="m-banner">
        <b style="width: 120px; height: 120px; right: -20px; top: -30px" />
        <b style="width: 60px; height: 60px; right: 90px; bottom: -18px" />
        <b style="width: 14px; height: 14px; right: 140px; top: 26px" />
        <div class="m-banner-text"><strong>IT服务平台</strong><span>遇到问题，随时提报，工程师及时响应</span></div>
      </div>
      <div class="m-entries">
        <div class="m-entry" @click="router.push('/catalog')"><span class="m-entry-icon"><van-icon name="apps-o" /></span>服务目录</div>
        <div class="m-entry" @click="router.push('/knowledge')"><span class="m-entry-icon knowledge"><van-icon name="bookmark-o" /></span>知识中心</div>
        <div class="m-entry" style="width: 90px" @click="router.push('/create')"><span class="m-entry-icon"><van-icon name="records-o" /></span>IT服务提报</div>
      </div>
    </div>

    <van-tabs v-model:active="tab" class="m-home-tabs" :line-width="56">
      <van-tab v-for="item in tabs" :key="item.key" :name="item.key" :title="`${item.label} (${item.total})`" />
    </van-tabs>
    <div class="m-cards" style="padding-top: 8px">
      <ticket-card v-for="ticket in current.items" :key="ticket.id" :ticket="ticket" :kind="current.kind" />
      <van-empty v-if="current.loaded && !current.items.length" image-size="100" description="暂无单据" />
    </div>
    <div v-if="current.total > current.items.length" class="m-more" @click="router.push({ path: '/tickets', query: { tab: current.list } })">查看更多</div>

    <div class="m-fab" @click="soon('智能助手')"><van-icon name="service-o" /></div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { showFailToast } from "vant";
import { api } from "../../api.js";
import { hasRole, isStaff, soon } from "../../session.js";
import TicketCard from "../components/TicketCard.vue";

const router = useRouter();
// "我的请求" are the user's own tickets; "我的任务" those waiting on the user as engineer or manager.
const sections = reactive({
  request: { key: "request", label: "我的请求", kind: "request", list: "mine", query: "scope=mine", items: [], total: 0, loaded: false },
  task: {
    key: "task", label: "我的任务", kind: "task", list: "todo",
    query: "scope=todo&status=pending_assignment&status=pending_acceptance&status=in_progress", items: [], total: 0, loaded: false,
  },
});
const tabs = computed(() => [
  ...(hasRole("submitter") ? [sections.request] : []),
  ...(isStaff() ? [sections.task] : []),
]);
const tab = ref(hasRole("submitter") ? "request" : "task");
const current = computed(() => sections[tab.value]);

onMounted(() => tabs.value.forEach(load));

async function load(section) {
  try {
    const list = await api(`/api/v1/tickets?${section.query}&limit=3`);
    Object.assign(section, { items: list.items, total: list.total, loaded: true });
  } catch (error) {
    showFailToast(error.message);
  }
}
</script>
