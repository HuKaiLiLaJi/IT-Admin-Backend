<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h1 class="page-title">工单导出</h1>
        <div class="page-desc">导出您有管理权限的处理组工单，CSV 格式，单次最多 10000 条</div>
      </div>
    </div>
    <t-card :bordered="false" class="panel export-panel">
      <t-form :data="form" label-align="top" @submit="submit">
        <div class="form-grid">
          <t-form-item label="关键词" name="q">
            <t-input v-model="form.q" :maxlength="200" clearable placeholder="标题、描述、运维系统或工单编号" />
          </t-form-item>
          <t-form-item label="处理组" name="group_id">
            <t-select v-model="form.group_id" clearable placeholder="全部">
              <t-option v-for="group in groups" :key="group" :value="group" :label="group" />
            </t-select>
          </t-form-item>
          <t-form-item label="状态" name="status">
            <t-select v-model="form.status" clearable placeholder="全部">
              <t-option v-for="[value, label] in exportStatuses" :key="value" :value="value" :label="label" />
            </t-select>
          </t-form-item>
          <t-form-item label="运维系统" name="service_system_id">
            <t-select v-model="form.service_system_id" clearable filterable placeholder="全部">
              <t-option v-for="system in session.systems" :key="system.id" :value="system.id" :label="system.name" />
            </t-select>
          </t-form-item>
        </div>
        <t-button theme="primary" type="submit" :loading="busy"><template #icon><download-icon /></template>导出 CSV</t-button>
      </t-form>
    </t-card>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue";
import { MessagePlugin } from "tdesign-vue-next";
import { DownloadIcon } from "tdesign-icons-vue-next";
import { api, saveBlob } from "../api.js";
import { session } from "../session.js";
const exportStatuses = [
  ["pending_assignment", "新建（待分派）"], ["pending_acceptance", "新建（已分派）"], ["in_progress", "处理中"],
  ["awaiting_confirmation", "已解决"], ["closed", "已关闭"], ["cancelled", "已取消"],
];

const form = reactive({ q: "", group_id: undefined, status: undefined, service_system_id: undefined });
const groups = ref(session.user.group_scopes.manager || []);
const busy = ref(false);

onMounted(async () => {
  try {
    groups.value = (await api("/api/v1/evaluation-statistics")).group_ids;
  } catch {
    // Fall back to the scopes returned with the signed-in identity.
  }
});

async function submit() {
  busy.value = true;
  try {
    const params = new URLSearchParams(Object.entries(form).filter(([, value]) => value && String(value).trim()).map(([key, value]) => [key, String(value).trim()]));
    saveBlob(await api(`/api/v1/tickets/export?${params}`, { blob: true }), "工单导出.csv");
    MessagePlugin.success("导出文件已生成");
  } catch (error) {
    MessagePlugin.error(error.message);
  } finally {
    busy.value = false;
  }
}
</script>
