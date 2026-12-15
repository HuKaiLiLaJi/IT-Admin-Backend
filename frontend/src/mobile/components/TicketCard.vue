<template>
  <div class="m-card" @click="router.push(`/tickets/${encodeURIComponent(ticket.id)}`)">
    <div class="m-card-head">
      <van-icon name="description" /><span class="m-card-title">{{ heading }}</span><status-tag :status="ticket.status" />
    </div>
    <div v-for="[label, value] in rows" :key="label" class="m-card-row"><span>{{ label }}:</span><span>{{ value || "-" }}</span></div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { useRouter } from "vue-router";
import { timeText, urgencyNames } from "../../labels.js";
import StatusTag from "./StatusTag.vue";

// request: the home "我的请求" card; task: "我的任务"; list: the ticket list.
const props = defineProps({ ticket: { type: Object, required: true }, kind: { type: String, default: "list" } });
const router = useRouter();
const heading = computed(() => (props.kind === "list" ? props.ticket.title : props.ticket.id));
const rows = computed(() => {
  const t = props.ticket;
  const submitter = t.submitter_name || t.submitter_id;
  if (props.kind === "request") {
    return [["标题", t.title], ["运维系统", t.system], ["当前处理组", t.group_name], ["当前处理人", t.assignee_name]];
  }
  if (props.kind === "task") {
    return [["标题", t.title], ["运维系统", t.system], ["紧急度", urgencyNames[t.urgency] || "中"], ["提单人", submitter],
      ["提单时间", timeText(t.created_at, true)]];
  }
  return [["单据编号", t.id], ["服务项名称", "IT服务提报"], ["提单时间", timeText(t.created_at, true)], ["提单人", submitter]];
});
</script>
