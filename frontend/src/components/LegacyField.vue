<template>
  <div class="legacy-field">
    <label class="legacy-label" :title="label">
      <span v-if="required" class="required">*</span>{{ label }}<help-circle-icon v-if="help" class="label-help" />
    </label>
    <div class="legacy-value-row">
      <div class="legacy-value" :class="{ multiline }">
        <span>{{ value }}</span>
        <search-icon v-if="suffix === 'search'" class="value-suffix" />
        <caret-down-small-icon v-if="suffix === 'select'" class="value-suffix" />
      </div>
      <span v-if="suffix === 'info'" class="square-btn plain"><info-circle-icon /></span>
    </div>
  </div>
</template>

<script setup>
import { CaretDownSmallIcon, HelpCircleIcon, InfoCircleIcon, SearchIcon } from "tdesign-icons-vue-next";

defineProps({
  label: { type: String, required: true }, value: { type: [String, Number], default: "" },
  required: Boolean, help: Boolean, multiline: Boolean, suffix: { type: String, default: "" },
});
</script>
