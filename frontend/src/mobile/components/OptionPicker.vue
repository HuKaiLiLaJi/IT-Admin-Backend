<template>
  <van-popup :show="show" position="bottom" round @update:show="emit('update:show', $event)" @open="open">
    <div class="m-sheet" style="height: 70vh">
      <div class="m-sheet-head">
        <span @click="emit('update:show', false)">取消</span><strong>{{ title }}</strong>
        <span class="confirm" @click="confirm">确认</span>
      </div>
      <div v-if="options.length > 6" class="m-sheet-search">
        <div class="m-search-box"><van-icon name="search" /><input v-model="word" placeholder="搜索选项"></div>
      </div>
      <div class="m-sheet-body">
        <div v-for="item in shown" :key="item.value" class="m-option" :class="{ active: picked === item.value }" @click="picked = item.value">
          <span>{{ item.label }}<small v-if="item.note" style="color: var(--m-text-45); margin-left: 8px">{{ item.note }}</small></span>
          <van-icon v-if="picked === item.value" name="success" />
        </div>
        <van-empty v-if="!shown.length" image-size="80" :description="emptyText" />
      </div>
    </div>
  </van-popup>
</template>

<script setup>
import { computed, ref } from "vue";

// options: [{ value, label, note? }]; "confirm" carries the chosen value (undefined when cleared).
const props = defineProps({
  show: Boolean, title: { type: String, default: "" }, options: { type: Array, default: () => [] },
  value: { type: [String, Number], default: undefined }, emptyText: { type: String, default: "暂无选项" },
});
const emit = defineEmits(["update:show", "confirm"]);
const word = ref("");
const picked = ref(props.value);
const shown = computed(() => props.options.filter((item) => !word.value.trim() || item.label.includes(word.value.trim())));

function open() {
  word.value = "";
  picked.value = props.value;
}

function confirm() {
  emit("confirm", picked.value);
  emit("update:show", false);
}
</script>
