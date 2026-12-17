<template>
  <div class="ticket-list" :class="{ collapsed }">
    <aside v-show="!collapsed" class="filter-panel">
      <div class="filter-head">
        <span>筛选器</span>
        <span class="filter-head-tools">
          <focus-icon title="定位" @click="soon('筛选器定位')" />
          <backtop-icon title="收起全部" @click="folded = folded.size ? new Set() : new Set(groups.map((group) => group.label))" />
        </span>
      </div>
      <t-input v-model="filterWord" class="filter-search" placeholder="搜索" clearable><template #prefix-icon><search-icon /></template></t-input>
      <div v-for="group in shownGroups" :key="group.label" class="filter-group">
        <div class="filter-group-title" @click="toggleGroup(group.label)">
          <caret-down-small-icon :class="{ folded: folded.has(group.label) }" />{{ group.label }}
        </div>
        <template v-if="!folded.has(group.label)">
          <div
            v-for="key in group.items" :key="key" class="filter-item" :class="{ active: view === key }"
            @click="choose(key)"
          >
            <component :is="views[key].icon" class="filter-item-icon" />
            <span class="filter-item-label">{{ views[key].label }}</span>
            <span v-if="key !== 'drafts'" class="filter-item-count">{{ counts[key] ?? 0 }}</span>
          </div>
        </template>
      </div>
    </aside>
    <span class="collapse-btn" :title="collapsed ? '展开筛选器' : '收起筛选器'" @click="collapsed = !collapsed">
      <chevron-left-double-icon :class="{ flipped: collapsed }" />
    </span>
    <section class="list-main">
      <div class="column-filters">
        <t-input v-model="filters.q" class="cf-wide" placeholder="请输入搜索内容" clearable @enter="search" @clear="search">
          <template #prefix-icon><search-icon /></template>
        </t-input>
        <t-input v-model="filters.ticket_no" class="cf" placeholder="编号" @enter="search" />
        <t-input v-model="filters.title" class="cf" placeholder="标题" @enter="search" />
        <t-select v-model="filters.service_system_id" class="cf-select" placeholder="运维系统" clearable filterable @change="search">
          <t-option v-for="system in session.systems" :key="system.id" :value="system.id" :label="system.name" />
        </t-select>
        <t-select v-model="filters.status" class="cf" placeholder="状态" clearable @change="search">
          <t-option v-for="([label], index) in statusFilters" :key="label" :value="index" :label="label" />
        </t-select>
        <t-select v-model="filters.type" class="cf-select" placeholder="单据类型" clearable @change="search">
          <t-option value="event" label="事件单" /><t-option value="demand" label="需求单" />
        </t-select>
        <t-input v-model="filters.assignee" class="cf-person" placeholder="当前处理人" @enter="search" />
        <t-input v-model="filters.submitter" class="cf-submitter" placeholder="提单人" @enter="search" />
        <t-select v-model="filters.urgency" class="cf-urgency" placeholder="紧急度" clearable @change="search">
          <template #suffixIcon><search-icon /></template>
          <t-option v-for="(label, value) in urgencyNames" :key="value" :value="value" :label="label" />
        </t-select>
        <span class="cf-link" @click="soon('添加搜索条件')">添加搜索 <caret-down-small-icon /></span>
        <span class="cf-sep" />
        <span class="cf-link" @click="soon('高级搜索')"><filter-icon /> 高级搜索</span>
        <span class="cf-spacer" />
        <span class="square-btn" title="更多" @click="refresh"><ellipsis-icon /></span>
      </div>
      <t-table
        row-key="id" :data="items" :columns="columns" :loading="loading" hover table-layout="fixed" class="legacy-table"
        @row-click="({ row }) => router.push(`${detailBase}/${encodeURIComponent(row.id)}`)"
      >
        <template #id="{ row }"><span class="id-link">{{ row.id }}</span></template>
        <template #status="{ row }"><status-tag :status="row.status" /></template>
        <template #type>事件单</template>
        <template #assignee="{ row }">{{ row.assignee_name || "" }}</template>
        <template #submitter="{ row }">{{ row.submitter_name || row.submitter_id }}</template>
        <template #urgency="{ row }">{{ urgencyNames[row.urgency] || "中" }}</template>
        <template #updated="{ row }">{{ timeText(row.updated_at, true) }}</template>
        <template #created="{ row }">{{ timeText(row.created_at, true) }}</template>
        <template #empty><empty-box /></template>
      </t-table>
      <div class="list-footer">
        <t-select v-model="page.size" class="page-size" :options="[10, 20, 50, 100].map((value) => ({ value, label: `${value} 条/页` }))" @change="search" />
        <span>显示{{ total ? (page.current - 1) * page.size + 1 : 0 }}-{{ (page.current - 1) * page.size + items.length }} 共 {{ total }} 条</span>
        <span class="page-arrow" :class="{ disabled: page.current <= 1 }" @click="go(page.current - 1)"><chevron-left-icon /></span>
        <span class="page-current">{{ page.current }}</span>
        <span class="page-arrow" :class="{ disabled: page.current >= pages }" @click="go(page.current + 1)"><chevron-right-icon /></span>
        <span>跳至</span>
        <t-input-number v-model="jump" class="page-jump" theme="normal" :min="1" :max="pages" @enter="go(jump)" @blur="go(jump)" />
        <span>页</span>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, h, onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { MessagePlugin } from "tdesign-vue-next";
import {
  BacktopIcon, CaretDownSmallIcon, ChevronLeftDoubleIcon, ChevronLeftIcon, ChevronRightIcon, EllipsisIcon, FilterIcon,
  FocusIcon, FolderIcon, HistoryIcon, SearchIcon, SettingIcon, StarIcon, TagIcon, TaskCheckedIcon, TaskIcon, UserCheckedIcon,
  UserTimeIcon,
} from "tdesign-icons-vue-next";
import { api } from "../api.js";
import { hasRole, session, soon } from "../session.js";
import { statusFilters, timeText, urgencyNames } from "../labels.js";
import StatusTag from "./StatusTag.vue";
import EmptyBox from "./EmptyBox.vue";

const props = defineProps({
  detailBase: { type: String, required: true },
  // mine: tickets the user submitted; handling: tickets assigned to the user or in groups the user manages.
  scope: { type: String, required: true },
  initialView: { type: String, default: "all" },
  initialQuery: { type: String, default: "" },
});
const router = useRouter();
const unresolved = ["pending_assignment", "pending_acceptance", "in_progress"];
// query null: an entry kept from the legacy platform with no data behind it yet.
const views = {
  all: { label: "全部", icon: TagIcon, query: {} },
  unresolved: { label: "未解决", icon: HistoryIcon, query: { status: unresolved } },
  // A submitter acts on results to confirm; the staff side of scope=todo is everything still unresolved.
  todo: {
    label: "待我处理", icon: UserTimeIcon,
    query: props.scope === "mine" ? { status: ["awaiting_confirmation"] } : { scope: "todo", status: unresolved },
  },
  resolved: { label: "已解决\\已完成", icon: TaskCheckedIcon, query: { status: ["awaiting_confirmation"] } },
  closed: { label: "已关闭\\已取消", icon: UserCheckedIcon, query: { status: ["closed", "cancelled"] } },
  favorites: { label: "收藏", icon: StarIcon, query: null },
  event: { label: "全部", icon: TaskIcon, query: {} },
  demand: { label: "全部", icon: TaskIcon, query: null },
  drafts: { label: "草稿箱", icon: FolderIcon, query: null },
};
const groups = [
  { label: "所有单据", items: ["all", "unresolved", "todo", "resolved", "closed", "favorites"] },
  { label: "事件单", items: ["event"] }, { label: "需求单", items: ["demand"] }, { label: "草稿箱", items: ["drafts"] },
];
const columns = [
  { colKey: "id", title: "编号", width: 156 },
  { colKey: "title", title: "标题", ellipsis: true, minWidth: 220 },
  { colKey: "system", title: "运维系统", width: 120, ellipsis: true },
  { colKey: "status", title: "状态", width: 132 },
  { colKey: "type", title: "单据类型", width: 120 },
  { colKey: "assignee", title: "当前处理人", width: 120, ellipsis: true },
  { colKey: "submitter", title: "提单人", width: 120, ellipsis: true },
  { colKey: "urgency", title: "紧急度", width: 90 },
  { colKey: "updated", title: "更新时间", width: 172 },
  { colKey: "created", title: "创建时间", width: 172 },
  { colKey: "gear", title: () => h(SettingIcon, { class: "table-setting", onClick: () => soon("列设置") }), width: 31, cell: () => "" },
];

// The server refuses scope=mine to accounts that cannot submit tickets; their list is simply empty.
const available = props.scope !== "mine" || hasRole("submitter");
const collapsed = ref(false);
const folded = ref(new Set());
const filterWord = ref("");
const view = ref(props.initialView);
const filters = reactive({
  q: props.initialQuery, ticket_no: "", title: "", service_system_id: undefined, status: undefined, type: undefined,
  assignee: "", submitter: "", urgency: undefined,
});
const page = reactive({ current: 1, size: 20 });
const jump = ref(1);
const items = ref([]);
const total = ref(0);
const counts = ref({});
const loading = ref(false);
const pages = computed(() => Math.max(1, Math.ceil(total.value / page.size)));
const shownGroups = computed(() => {
  const word = filterWord.value.trim();
  if (!word) return groups;
  return groups.map((group) => ({ ...group, items: group.items.filter((key) => views[key].label.includes(word) || group.label.includes(word)) }))
    .filter((group) => group.items.length);
});

function toggleGroup(label) {
  const next = new Set(folded.value);
  if (next.has(label)) next.delete(label); else next.add(label);
  folded.value = next;
}

// Combine the sidebar view with the column filters. Returns null when nothing can match.
function buildQuery() {
  const base = views[view.value].query;
  if (!available || !base || filters.type === "demand") return null;
  const params = new URLSearchParams({ scope: base.scope || props.scope });
  let statuses = base.status || null;
  if (filters.status != null) {
    const picked = statusFilters[filters.status][1];
    statuses = statuses ? statuses.filter((status) => picked.includes(status)) : picked;
    if (!statuses.length) return null;
  }
  for (const status of statuses || []) params.append("status", status);
  for (const key of ["q", "ticket_no", "title", "assignee", "submitter"]) {
    if (filters[key].trim()) params.set(key, filters[key].trim());
  }
  if (filters.service_system_id) params.set("service_system_id", filters.service_system_id);
  if (filters.urgency) params.set("urgency", filters.urgency);
  return params;
}

async function load() {
  loading.value = true;
  try {
    const params = buildQuery();
    if (params) {
      params.set("limit", page.size);
      params.set("offset", (page.current - 1) * page.size);
      const list = await api(`/api/v1/tickets?${params}`);
      items.value = list.items;
      total.value = list.total;
    } else {
      items.value = [];
      total.value = 0;
    }
    jump.value = page.current;
  } catch (error) {
    MessagePlugin.error(error.message);
  } finally {
    loading.value = false;
  }
}

async function loadCounts() {
  if (!available) return;
  const keys = Object.keys(views).filter((key) => views[key].query && key !== "event");
  try {
    const results = await Promise.all(keys.map((key) => {
      const { scope = props.scope, status = [] } = views[key].query;
      const params = new URLSearchParams({ limit: "1", scope });
      for (const value of status) params.append("status", value);
      return api(`/api/v1/tickets?${params}`);
    }));
    counts.value = Object.fromEntries(keys.map((key, index) => [key, results[index].total]));
    counts.value.event = counts.value.all;
  } catch {
    // Counts are informative; the list itself reports load errors.
  }
}

function search() {
  page.current = 1;
  load();
}

function choose(key) {
  view.value = key;
  search();
}

function go(target) {
  const next = Math.min(pages.value, Math.max(1, Number(target) || 1));
  if (next === page.current) {
    jump.value = next;
    return;
  }
  page.current = next;
  load();
}

function refresh() {
  load();
  loadCounts();
}

onMounted(refresh);
defineExpose({ refresh });
</script>
