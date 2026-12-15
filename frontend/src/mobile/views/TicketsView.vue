<template>
  <div>
    <div class="m-sticky">
      <div class="m-search">
        <div class="m-search-box">
          <van-icon name="search" />
          <input v-model="word" type="search" enterkeyhint="search" placeholder="搜索" @keyup.enter="reload" @search="reload">
          <van-icon v-if="word" name="clear" @click="word = ''; reload()" />
        </div>
      </div>
      <div class="m-list-tabs">
        <van-tabs v-model:active="tab" :ellipsis="false" swipe-threshold="4" :line-width="40" @change="reload">
          <van-tab v-for="item in tabDefs" :key="item.key" :name="item.key" :title="item.label" />
        </van-tabs>
        <div class="m-list-tools"><van-icon name="sort" @click="soon('排序')" /><van-icon name="filter-o" @click="soon('高级筛选')" /></div>
      </div>
      <div v-if="tab === 'drafts'" class="m-chips">
        <span class="m-chip" @click="soon('标题筛选')">标题<van-icon name="arrow-down" /></span>
        <span class="m-chip" @click="soon('服务项筛选')">服务项名称<van-icon name="arrow-down" /></span>
        <span class="m-link" @click="soon('清空草稿')"><van-icon name="delete-o" />清空草稿</span>
      </div>
      <div v-else class="m-chips">
        <span class="m-chip" :class="{ active: urgency }" @click="picker = 'urgency'">{{ urgency ? urgencyNames[urgency] : "优先级" }}<van-icon name="arrow-down" /></span>
        <span class="m-chip" :class="{ active: status != null }" @click="picker = 'status'">{{ status != null ? statusFilters[status][0] : "状态" }}<van-icon name="arrow-down" /></span>
      </div>
    </div>

    <van-list v-model:loading="loading" :finished="finished" :immediate-check="false" finished-text="" @load="loadMore">
      <div class="m-cards" style="padding-top: 8px">
        <ticket-card v-for="ticket in items" :key="ticket.id" :ticket="ticket" />
      </div>
    </van-list>
    <van-empty v-if="finished && !items.length" image-size="120" description="暂无单据" />
    <div v-else-if="finished" class="m-end">— 没有更多内容了 —</div>

    <option-picker
      :show="picker === 'urgency'" title="优先级" :value="urgency || ''" :options="urgencyOptions"
      @update:show="picker = null" @confirm="(value) => { urgency = value || null; reload(); }"
    />
    <option-picker
      :show="picker === 'status'" title="状态" :value="status ?? ''" :options="statusOptions"
      @update:show="picker = null" @confirm="(value) => { status = value === '' || value == null ? null : value; reload(); }"
    />
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { useRoute } from "vue-router";
import { showFailToast } from "vant";
import { api } from "../../api.js";
import { hasRole, soon } from "../../session.js";
import { statusFilters, urgencyNames } from "../../labels.js";
import TicketCard from "../components/TicketCard.vue";
import OptionPicker from "../components/OptionPicker.vue";

const route = useRoute();
const PAGE = 20;
// The legacy mobile tabs. Drafts are not kept by this system; "高优先级" covers 最紧急 and 高.
const tabDefs = [
  { key: "drafts", label: "草稿箱", query: null },
  { key: "all", label: "全部", query: {} },
  { key: "mine", label: "我提交的", query: { scope: "mine" } },
  { key: "doing", label: "我处理中", query: { scope: "todo", status: ["in_progress"] } },
  { key: "claim", label: "待认领", query: { scope: "todo", status: ["pending_assignment", "pending_acceptance"] } },
  { key: "high", label: "高优先级", query: {}, urgencies: ["MORE_HIGH", "HIGH"] },
];
const aliases = { todo: "claim" };
const initial = aliases[route.query.tab] || route.query.tab;
const tab = ref(tabDefs.some((item) => item.key === initial) ? initial : hasRole("submitter") ? "mine" : "all");
const word = ref(typeof route.query.q === "string" ? route.query.q : "");
const urgency = ref(null);
const status = ref(null);
const picker = ref(null);
const items = ref([]);
const loading = ref(false);
const finished = ref(false);
const urgencyOptions = [{ value: "", label: "全部" }, ...Object.entries(urgencyNames).map(([value, label]) => ({ value, label }))];
const statusOptions = [{ value: "", label: "全部" }, ...statusFilters.map(([label], index) => ({ value: index, label }))];

// Combine the tab with the chips; null when nothing can match.
function params(urgencyValue) {
  const def = tabDefs.find((item) => item.key === tab.value);
  if (!def.query || (def.query.scope === "mine" && !hasRole("submitter"))) return null;
  const query = new URLSearchParams();
  if (def.query.scope) query.set("scope", def.query.scope);
  let statuses = def.query.status || null;
  if (status.value != null) {
    const picked = statusFilters[status.value][1];
    statuses = statuses ? statuses.filter((item) => picked.includes(item)) : picked;
    if (!statuses.length) return null;
  }
  for (const item of statuses || []) query.append("status", item);
  if (word.value.trim()) query.set("q", word.value.trim());
  if (urgencyValue) query.set("urgency", urgencyValue);
  return query;
}

async function fetchPage(offset) {
  const def = tabDefs.find((item) => item.key === tab.value);
  let urgencies = def.urgencies || [urgency.value];
  if (def.urgencies && urgency.value) urgencies = urgencies.filter((item) => item === urgency.value);
  const lists = [];
  for (const value of urgencies) {
    const query = params(value);
    if (!query) continue;
    // Several urgencies are merged on one page; high-priority tickets are few.
    query.set("limit", urgencies.length > 1 ? 100 : PAGE);
    query.set("offset", urgencies.length > 1 ? 0 : offset);
    lists.push(await api(`/api/v1/tickets?${query}`));
  }
  const merged = lists.flatMap((list) => list.items).sort((a, b) => b.created_at - a.created_at || b.id.localeCompare(a.id));
  const total = lists.reduce((sum, list) => sum + list.total, 0);
  return { items: merged, done: urgencies.length > 1 || offset + merged.length >= total };
}

let generation = 0;
async function loadMore() {
  const mine = generation;
  loading.value = true;
  try {
    const page = await fetchPage(items.value.length);
    if (mine !== generation) return;
    items.value = [...items.value, ...page.items];
    finished.value = page.done;
  } catch (error) {
    if (mine === generation) {
      finished.value = true;
      showFailToast(error.message);
    }
  } finally {
    if (mine === generation) loading.value = false;
  }
}

function reload() {
  generation += 1;
  items.value = [];
  finished.value = false;
  loadMore();
}

onMounted(reload);
</script>
