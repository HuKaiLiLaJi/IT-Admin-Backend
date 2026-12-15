<template>
  <t-dialog
    :visible="Boolean(config)" :header="config?.title" :width="config?.width || '560px'" :close-on-overlay-click="false" @close="emit('close')"
  >
    <p v-if="config?.message" class="dialog-message">{{ config.message }}</p>
    <t-form v-if="config?.fields?.length" class="dialog-form" label-align="right" label-width="96px">
      <t-form-item v-for="field in config.fields" :key="field.name" :label="field.label" :required-mark="field.required !== false">
        <t-radio-group v-if="field.type === 'radio'" v-model="values[field.name]" variant="default-filled">
          <t-radio-button v-for="[value, label] in field.options" :key="value" :value="value">{{ label }}</t-radio-button>
        </t-radio-group>
        <t-select v-else-if="field.options" v-model="values[field.name]" placeholder="请选择" filterable>
          <t-option v-for="[value, label] in field.options" :key="value" :value="value" :label="label" />
        </t-select>
        <template v-else-if="field.type === 'files'">
          <div class="upload-box">
            <input ref="fileInput" type="file" multiple hidden @change="pickFiles">
            <t-button variant="outline" @click="fileInput[0].click()"><template #icon><upload-icon /></template>选择文件</t-button>
            <span class="field-hint">最多 5 个，单个不超过 10 MB</span>
            <div v-for="(file, index) in files" :key="index" class="file-row">
              <file-icon /><span class="file-name">{{ file.name }}</span>
              <t-link theme="danger" hover="color" @click="removeFile(index)">移除</t-link>
            </div>
          </div>
        </template>
        <div v-else class="paste-target" @paste="pasteImages">
          <t-textarea
            v-model="values[field.name]" :maxlength="10000" :autosize="{ minRows: 3, maxRows: 8 }"
            :placeholder="field.placeholder"
          />
        </div>
      </t-form-item>
    </t-form>
    <!-- Legacy order: confirm first, then an outlined cancel. -->
    <template #footer>
      <t-button :theme="config?.danger ? 'danger' : 'primary'" :loading="busy" @click="submit">{{ config?.confirm || "确定" }}</t-button>
      <t-button theme="primary" variant="outline" :disabled="busy" @click="emit('close')">取消</t-button>
    </template>
  </t-dialog>
</template>

<script setup>
import { reactive, ref, watch } from "vue";
import { MessagePlugin } from "tdesign-vue-next";
import { FileIcon, UploadIcon } from "tdesign-icons-vue-next";
import { uploadFiles } from "../api.js";
import { pastedImages } from "../paste.js";

// config: { title, fields, message, confirm, danger, validate(values), run(values, fileIds) }
const props = defineProps({ config: { type: Object, default: null } });
const emit = defineEmits(["close"]);
const values = reactive({});
const files = ref([]);
const fileInput = ref([]);
let uploaded = [];
const busy = ref(false);

watch(() => props.config, (config) => {
  for (const key of Object.keys(values)) delete values[key];
  for (const field of config?.fields || []) values[field.name] = field.value ?? (field.options && field.type !== "radio" ? undefined : field.options?.[0]?.[0] ?? "");
  files.value = [];
  uploaded = [];
});

function addFiles(picked) {
  if (files.value.length + picked.length > 5) MessagePlugin.warning("附件最多 5 个，超出部分未添加");
  files.value = [...files.value, ...picked].slice(0, 5);
  uploaded = [];
}

function pickFiles(event) {
  addFiles([...event.target.files]);
  event.target.value = "";
}

// Only dialogs that carry an attachment field turn pasted screenshots into files.
function pasteImages(event) {
  if (!props.config?.fields?.some((field) => field.type === "files")) return;
  const images = pastedImages(event);
  if (!images.length) return;
  addFiles(images);
  MessagePlugin.success(`已将 ${images.length} 张截图添加为附件`);
}

function removeFile(index) {
  files.value.splice(index, 1);
  uploaded = [];
}

async function submit() {
  const config = props.config;
  for (const field of config.fields || []) {
    const value = values[field.name];
    if (field.required !== false && field.type !== "files" && (value == null || String(value).trim() === "")) {
      MessagePlugin.warning(`请填写${field.label}`);
      return;
    }
  }
  const problem = config.validate?.(values, files.value);
  if (problem) {
    MessagePlugin.warning(problem);
    return;
  }
  busy.value = true;
  try {
    if (files.value.length && !uploaded.length) uploaded = await uploadFiles(files.value);
    await config.run({ ...values }, uploaded);
    emit("close");
  } catch (error) {
    MessagePlugin.error(error.message);
  } finally {
    busy.value = false;
  }
}
</script>
