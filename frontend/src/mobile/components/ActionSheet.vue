<template>
  <van-popup :show="Boolean(config)" position="bottom" round :close-on-click-overlay="!busy" @update:show="(open) => !open && close()">
    <div v-if="config" class="m-sheet">
      <div class="m-sheet-head">
        <span @click="close">取消</span><strong>{{ config.title }}</strong>
        <span class="confirm" :class="{ danger: config.danger }" @click="submit">{{ busy ? "提交中…" : config.confirm || "确定" }}</span>
      </div>
      <div class="m-sheet-body">
        <div v-if="config.message" class="m-sheet-message">{{ config.message }}</div>
        <van-cell-group>
          <template v-for="field in config.fields" :key="field.name">
            <van-field
              v-if="field.options && field.type !== 'radio'" :label="field.label" :required="field.required !== false" readonly is-link
              :model-value="optionLabel(field)" placeholder="请选择" @click="pickerField = field"
            />
            <van-field v-else-if="field.type === 'radio'" :label="field.label" :required="field.required !== false">
              <template #input>
                <van-radio-group v-model="values[field.name]">
                  <van-radio v-for="[value, label] in field.options" :key="value" :name="value" style="margin-bottom: 6px">{{ label }}</van-radio>
                </van-radio-group>
              </template>
            </van-field>
            <van-field v-else-if="field.type === 'files'" :label="field.label">
              <template #input>
                <div style="width: 100%">
                  <div v-for="(file, index) in files" :key="file.name + index" class="m-file">
                    <span class="m-file-icon"><van-icon name="description" /></span>
                    <div class="m-file-main"><div class="m-file-name">{{ file.name }}</div><div class="m-file-size">{{ fileSize(file.size) }}</div></div>
                    <van-icon name="cross" @click="removeFile(index)" />
                  </div>
                  <label class="m-upload"><van-icon name="upgrade" />上传附件<input type="file" multiple hidden @change="pickFiles"></label>
                </div>
              </template>
            </van-field>
            <van-field
              v-else v-model="values[field.name]" :label="field.label" :required="field.required !== false" type="textarea"
              rows="3" autosize :maxlength="field.maxlength || 10000" :placeholder="field.placeholder || ''"
            />
          </template>
        </van-cell-group>
        <div style="height: 24px" />
      </div>
    </div>
  </van-popup>
  <option-picker
    :show="Boolean(pickerField)" :title="pickerField?.label" :value="pickerField ? values[pickerField.name] : undefined"
    :options="(pickerField?.options || []).map(([value, label]) => ({ value, label }))" empty-text="没有可选的人员"
    @update:show="(open) => !open && (pickerField = null)" @confirm="(value) => (values[pickerField.name] = value)"
  />
</template>

<script setup>
import { reactive, ref, watch } from "vue";
import { showFailToast, showToast } from "vant";
import { uploadFiles } from "../../api.js";
import { fileSize } from "../../labels.js";
import OptionPicker from "./OptionPicker.vue";

// config: { title, fields: [{ name, label, options?, type?, required?, placeholder? }], message, confirm, danger, validate(values, files), run(values, fileIds) }
// The same shape as the desktop ActionDialog, so the actions read alike on both page sets.
const props = defineProps({ config: { type: Object, default: null } });
const emit = defineEmits(["close"]);
const values = reactive({});
const files = ref([]);
const pickerField = ref(null);
const busy = ref(false);
let uploaded = [];

watch(() => props.config, (config) => {
  for (const key of Object.keys(values)) delete values[key];
  for (const field of config?.fields || []) values[field.name] = field.value ?? (field.type === "radio" ? field.options?.[0]?.[0] : undefined);
  files.value = [];
  uploaded = [];
});

const optionLabel = (field) => field.options.find(([value]) => value === values[field.name])?.[1] || "";

function pickFiles(event) {
  const picked = [...event.target.files];
  if (files.value.length + picked.length > 5) showToast("附件最多 5 个，超出部分未添加");
  files.value = [...files.value, ...picked].slice(0, 5);
  uploaded = [];
  event.target.value = "";
}

function removeFile(index) {
  files.value.splice(index, 1);
  uploaded = [];
}

function close() {
  if (!busy.value) emit("close");
}

async function submit() {
  const config = props.config;
  if (busy.value) return;
  for (const field of config.fields || []) {
    const value = values[field.name];
    if (field.required !== false && field.type !== "files" && (value == null || String(value).trim() === "")) {
      showToast(`请${field.options ? "选择" : "填写"}${field.label}`);
      return;
    }
  }
  const problem = config.validate?.(values, files.value);
  if (problem) {
    showToast(problem);
    return;
  }
  busy.value = true;
  try {
    if (files.value.length && !uploaded.length) uploaded = await uploadFiles(files.value);
    await config.run({ ...values }, uploaded);
    busy.value = false;
    emit("close");
  } catch (error) {
    showFailToast(error.message);
  } finally {
    busy.value = false;
  }
}
</script>
