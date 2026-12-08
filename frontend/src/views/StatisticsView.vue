<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h1 class="page-title">评价统计</h1>
        <div class="page-desc" v-if="data">处理组：{{ groups }} · 统计截至 {{ timeText(data.as_of) }}</div>
      </div>
    </div>
    <t-loading v-if="!data" class="detail-loading" />
    <template v-else>
      <div class="stat-grid stat-grid-7">
        <div v-for="[label, value] in metrics" :key="label" class="stat-card static">
          <div class="stat-label">{{ label }}</div>
          <div class="stat-value">{{ value }}</div>
        </div>
      </div>
      <t-card :bordered="false" class="panel" title="评价分布">
        <t-table row-key="source" :data="rows" :columns="columns" size="medium" />
        <div class="field-hint table-note">
          主动参与率 = 员工主动评价的工单数 ÷ 全部已关闭工单数（含仍在评价期内的工单）。到期自动好评按五星记录，由定期任务生成。
        </div>
      </t-card>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { MessagePlugin } from "tdesign-vue-next";
import { api } from "../api.js";
import { sourceNames, timeText } from "../labels.js";

const data = ref(null);
const groups = computed(() => data.value.group_ids.join("、") || "无");
const metrics = computed(() => [
  ["已关闭", data.value.closed_total], ["员工评价", data.value.active_total], ["自动好评", data.value.automatic_total],
  ["未评价", data.value.unevaluated_total], ["逾期未评价", data.value.overdue_unevaluated],
  ["主动参与率", data.value.participation_rate == null ? "–" : `${(data.value.participation_rate * 100).toFixed(1)}%`],
  ["员工平均星级", data.value.average_stars == null ? "–" : `${data.value.average_stars.toFixed(1)} 星`],
]);
const columns = [
  { colKey: "label", title: "来源" }, { colKey: "good", title: "好评（4～5 星）" }, { colKey: "neutral", title: "中评（3 星）" }, { colKey: "bad", title: "差评（1～2 星）" },
];
const rows = computed(() => ["active", "automatic"].map((source) => ({ source, label: sourceNames[source], ...data.value[source] })));

onMounted(async () => {
  try {
    data.value = await api("/api/v1/evaluation-statistics");
  } catch (error) {
    MessagePlugin.error(error.message);
  }
});
</script>
