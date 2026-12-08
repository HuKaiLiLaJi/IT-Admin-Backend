<template>
  <div class="form-page">
    <div class="crumbs">
      <router-link to="/home">首页</router-link><span>/</span><router-link to="/catalog/common">服务目录</router-link><span>/</span><b>IT服务提报</b>
    </div>
    <div class="form-scroll">
      <div class="form-head">
        <h1>IT服务提报</h1>
        <div class="form-head-sub">IT服务提报</div>
      </div>
      <div v-if="intake.previousTicket" class="notice-box">本次提报将关联原单据 {{ intake.previousTicket }}</div>
      <div v-if="intake.conversation?.ticket_id" class="notice-box warning">
        本次提报已生成单据 {{ intake.conversation.ticket_id }}，再次提交只会返回该单据。
      </div>

      <div class="section-title">提单人信息</div>
      <div class="form-grid-2">
        <div class="legacy-field">
          <label class="legacy-label"><span class="required">*</span>提单人</label>
          <t-input :value="session.user.display_name" readonly><template #suffix-icon><search-icon /></template></t-input>
        </div>
        <div class="legacy-field">
          <label class="legacy-label">提单人部门<help-circle-icon class="label-help" /></label>
          <t-input :value="session.user.department || ''" disabled placeholder="" />
        </div>
        <div class="legacy-field">
          <label class="legacy-label">提单人邮箱</label>
          <t-input :value="session.user.email || ''" disabled placeholder="" />
        </div>
        <div class="legacy-field">
          <label class="legacy-label">提单人Base地</label>
          <t-select v-model="intake.form.location" clearable placeholder="">
            <t-option v-for="item in locations" :key="item" :value="item" :label="item" />
          </t-select>
        </div>
      </div>

      <div class="section-title">提报信息</div>
      <div class="form-grid-1">
        <div class="legacy-field">
          <label class="legacy-label">IT工程师</label>
          <t-input disabled placeholder="提交后由分派人员指定"><template #suffix-icon><search-icon /></template></t-input>
        </div>
        <div class="legacy-field">
          <label class="legacy-label"><span class="required">*</span>运维系统</label>
          <t-select v-model="intake.form.service_system_id" filterable placeholder="" :status="errors.system ? 'error' : 'default'">
            <t-option v-for="system in session.systems" :key="system.id" :value="system.id" :label="system.name" />
          </t-select>
        </div>
        <div class="legacy-field">
          <label class="legacy-label"><span class="required">*</span>标题</label>
          <t-input v-model="intake.form.title" :maxlength="200" :status="errors.title ? 'error' : 'default'" />
        </div>
        <div class="legacy-field">
          <label class="legacy-label"><span class="required">*</span>描述</label>
          <t-textarea
            v-model="intake.form.description" class="desc-input" :maxlength="10000" :autosize="{ minRows: 8, maxRows: 16 }"
            :status="errors.description ? 'error' : 'default'" placeholder="问题现象、发生时间、影响范围，以及已尝试的操作"
          />
        </div>
        <div class="legacy-field">
          <label class="legacy-label">相关文档附件</label>
          <div>
            <input ref="fileInput" type="file" multiple hidden @change="pickFiles">
            <t-button variant="outline" theme="primary" :disabled="Boolean(intake.conversation?.ticket_id)" @click="fileInput.click()">
              <template #icon><cloud-upload-icon /></template>点击上传
            </t-button>
            <div v-for="(file, index) in intake.files" :key="index" class="upload-row">
              <attach-icon /><span>{{ file.name }}</span><span class="file-size">{{ fileSize(file.size) }}</span>
              <close-icon class="upload-remove" @click="removeFile(index)" />
            </div>
          </div>
        </div>
      </div>
    </div>
    <div class="form-footer">
      <t-button theme="primary" size="large" class="footer-btn" :loading="busy" @click="submit">提 交</t-button>
      <t-button variant="outline" theme="primary" size="large" class="footer-btn" @click="soon('存为草稿')">存为草稿</t-button>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { MessagePlugin } from "tdesign-vue-next";
import { AttachIcon, CloseIcon, CloudUploadIcon, HelpCircleIcon, SearchIcon } from "tdesign-icons-vue-next";
import { api, uploadFiles } from "../api.js";
import { intake, resetIntake, session, soon } from "../session.js";
import { fileSize, locations } from "../labels.js";

const route = useRoute();
const router = useRouter();
const fileInput = ref();
const busy = ref(false);
const errors = reactive({ system: false, title: false, description: false });

onMounted(() => {
  const previous = typeof route.query.previous === "string" ? route.query.previous : null;
  if (previous && intake.previousTicket !== previous) resetIntake(previous);
  if (!intake.form.location && session.user.location) intake.form.location = session.user.location;
});

function pickFiles(event) {
  intake.files = [...intake.files, ...event.target.files].slice(0, 5);
  intake.uploadedIds = [];
  event.target.value = "";
}

function removeFile(index) {
  intake.files.splice(index, 1);
  intake.uploadedIds = [];
}

async function submit() {
  const form = intake.form;
  Object.assign(errors, { system: !form.service_system_id, title: !form.title.trim(), description: !form.description.trim() });
  if (errors.system || errors.title || errors.description) return MessagePlugin.warning("请填写必填项");
  busy.value = true;
  try {
    // A conversation yields at most one ticket, so a retry after a lost response returns the same ticket.
    if (!intake.conversation) {
      intake.conversation = await api("/api/v1/conversations", {
        method: "POST", body: intake.previousTicket ? { previous_ticket_id: intake.previousTicket } : {},
      });
    }
    if (!intake.conversation.ticket_id && intake.files.length && !intake.uploadedIds.length) {
      intake.uploadedIds = await uploadFiles(intake.files);
    }
    const body = { ...form, file_ids: intake.uploadedIds };
    if (!body.location) delete body.location;
    const ticket = await api(`/api/v1/conversations/${encodeURIComponent(intake.conversation.id)}/ticket`, { method: "POST", body });
    resetIntake();
    router.replace({ path: "/catalog/it-service/submitted", query: { id: ticket.id, title: ticket.title } });
  } catch (error) {
    MessagePlugin.error(error.message);
  } finally {
    busy.value = false;
  }
}
</script>
