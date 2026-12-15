<template>
  <div class="m-has-footer">
    <div v-if="intake.previousTicket" class="m-notice info">再次报障，关联原工单 {{ intake.previousTicket }}</div>
    <div class="m-section editable">
      <div class="m-section-title">提单人信息</div>
      <van-cell title="提单人" required><person-chip :name="session.user.display_name" /></van-cell>
      <van-cell title="提单人邮箱" :value="session.user.email || ''" />
      <van-cell title="提单人部门" :value="session.user.department || ''" />
      <van-cell title="提单人Base地" is-link :value="form.location || ''" @click="picker = 'location'" />
    </div>

    <div class="m-section editable">
      <div class="m-section-title">提报信息</div>
      <van-cell title="IT工程师" is-link @click="openEngineers">
        <person-chip v-if="engineerName" :name="engineerName" /><span v-else-if="!form.service_system_id" style="color: var(--m-text-45)">先选择运维系统</span>
      </van-cell>
      <van-cell title="运维系统" required is-link :value="systemName" @click="picker = 'system'" />
      <van-field v-model="form.title" label="标题" required maxlength="200" placeholder="请输入" :disabled="locked" />
      <van-field v-model="form.description" label="描述" required type="textarea" rows="3" autosize maxlength="10000" placeholder="请描述遇到的问题" :disabled="locked" />
      <div class="m-cell-block" style="background: #fff">
        <div class="m-cell-label">相关文档附件</div>
        <div v-for="(file, index) in intake.files" :key="file.name + index" class="m-file">
          <span class="m-file-icon">{{ (file.name.split(".").pop() || "F").slice(0, 1).toUpperCase() }}</span>
          <div class="m-file-main"><div class="m-file-name">{{ file.name }}</div><div class="m-file-size">{{ fileSize(file.size) }}</div></div>
          <van-icon v-if="!locked" name="cross" @click="removeFile(index)" />
        </div>
        <label v-if="!locked" class="m-upload"><van-icon name="upgrade" />上传附件<input type="file" multiple hidden @change="pickFiles"></label>
      </div>
    </div>

    <div class="m-footer">
      <van-button plain type="primary" @click="soon('存为草稿')">存为草稿</van-button>
      <van-button type="primary" :loading="busy" loading-text="提交中…" @click="submit">提交</van-button>
    </div>

    <option-picker
      :show="picker === 'location'" title="提单人Base地" :value="form.location" :options="locations.map((name) => ({ value: name, label: name }))"
      @update:show="picker = null" @confirm="(value) => (form.location = value || form.location)"
    />
    <option-picker
      :show="picker === 'system'" title="运维系统" :value="form.service_system_id"
      :options="session.systems.map((item) => ({ value: item.id, label: item.name }))"
      @update:show="picker = null" @confirm="pickSystem"
    />
    <option-picker
      :show="picker === 'engineer'" title="IT工程师" :value="form.assignee_id" empty-text="该运维系统暂无可指定的工程师"
      :options="[{ value: '', label: '不指定（自动分派）' }, ...engineers.map((item) => ({ value: item.id, label: item.display_name }))]"
      @update:show="picker = null" @confirm="(value) => (form.assignee_id = value || undefined)"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { showFailToast, showSuccessToast, showToast } from "vant";
import { api, uploadFiles } from "../../api.js";
import { intake, resetIntake, session, soon } from "../../session.js";
import { fileSize, locations } from "../../labels.js";
import PersonChip from "../components/PersonChip.vue";
import OptionPicker from "../components/OptionPicker.vue";

const route = useRoute();
const router = useRouter();
const busy = ref(false);
const picker = ref(null);
const engineers = ref([]);
// resetIntake replaces the form object, so always read the current one.
const form = computed(() => intake.form);
// After the ticket exists the conversation only returns it, so the content can no longer change.
const locked = computed(() => Boolean(intake.conversation?.ticket_id));
const systemName = computed(() => session.systems.find((item) => item.id === form.value.service_system_id)?.name || "");
const engineerName = computed(() => engineers.value.find((item) => item.id === form.value.assignee_id)?.display_name || "");

onMounted(() => {
  const previous = typeof route.query.previous === "string" ? route.query.previous : null;
  if (previous && intake.previousTicket !== previous) resetIntake(previous);
  if (!form.value.location && session.user.location) form.value.location = session.user.location;
  loadEngineers();
});

function pickSystem(value) {
  if (value === form.value.service_system_id) return;
  form.value.service_system_id = value;
  // Engineers belong to the system's support group, so the choice resets with the system.
  form.value.assignee_id = undefined;
  loadEngineers();
}

function openEngineers() {
  if (!form.value.service_system_id) return showToast("请先选择运维系统");
  picker.value = "engineer";
}

async function loadEngineers() {
  const systemId = form.value.service_system_id;
  engineers.value = [];
  if (!systemId) return;
  try {
    const items = (await api(`/api/v1/service-systems/${encodeURIComponent(systemId)}/handlers`)).items;
    if (form.value.service_system_id === systemId) engineers.value = items;
  } catch (error) {
    showFailToast(error.message);
  }
}

function pickFiles(event) {
  const picked = [...event.target.files];
  if (intake.files.length + picked.length > 5) showToast("附件最多 5 个，超出部分未添加");
  intake.files = [...intake.files, ...picked].slice(0, 5);
  intake.uploadedIds = [];
  event.target.value = "";
}

function removeFile(index) {
  intake.files.splice(index, 1);
  intake.uploadedIds = [];
}

async function submit() {
  if (!form.value.service_system_id) return showToast("请选择运维系统");
  if (!form.value.title.trim()) return showToast("请填写标题");
  if (!form.value.description.trim()) return showToast("请填写描述");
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
    const body = { ...form.value, file_ids: intake.uploadedIds };
    if (!body.location) delete body.location;
    if (!body.assignee_id) delete body.assignee_id;
    const ticket = await api(`/api/v1/conversations/${encodeURIComponent(intake.conversation.id)}/ticket`, { method: "POST", body });
    resetIntake();
    showSuccessToast("提交成功");
    router.replace(`/tickets/${encodeURIComponent(ticket.id)}`);
  } catch (error) {
    showFailToast(error.message);
  } finally {
    busy.value = false;
  }
}
</script>
