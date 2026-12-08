<template>
  <t-drawer :visible="visible" size="890px" :footer="false" header="消息中心" class="message-drawer" @close="emit('close')">
    <div class="message-body">
      <div class="message-list">
        <div class="message-tabs">
          <span v-for="[key, label] in tabList" :key="key" class="message-tab" :class="{ active: tab === key }" @click="tab = key; current = null">{{ label }}</span>
          <ellipsis-icon class="message-more" @click="markAll" />
        </div>
        <div class="message-search">
          <t-input v-model="keyword" placeholder="搜索消息" clearable><template #prefix-icon><search-icon /></template></t-input>
          <span class="square-btn active"><view-list-icon /></span>
          <span class="square-btn" @click="soon('消息卡片视图')"><view-module-icon /></span>
        </div>
        <div v-if="!shown.length" class="message-none"><span>暂无数据</span></div>
        <div
          v-for="item in shown" :key="item.ticket.id" class="message-item" :class="{ active: current === item }"
          @click="open(item)"
        >
          <span class="message-icon"><file-icon /></span>
          <div class="message-main">
            <div class="message-title" :class="{ unread: !item.read }">{{ item.title }}</div>
            <div class="message-summary">您好!{{ item.lines.join("") }}</div>
          </div>
          <span class="message-time">{{ relativeText(item.ticket.updated_at) }}</span>
        </div>
      </div>
      <div class="message-detail">
        <template v-if="current">
          <h3 class="message-detail-title">{{ current.title }}</h3>
          <div class="message-meta">
            <span>提交人：<span class="mini-avatar" :style="{ background: avatarColor(current.sender) }">{{ current.sender.slice(0, 1) }}</span>{{ current.sender }}</span>
            <span>提单时间：<time-icon class="meta-clock" />{{ relativeText(current.ticket.created_at) }}</span>
          </div>
          <div class="message-content">
            <p>您好!</p><p>&nbsp;</p>
            <p v-for="line in current.lines" :key="line">{{ line }}</p>
            <p>请点击<t-link theme="primary" hover="color" @click="go(current)">查看</t-link>该服务单详情。</p>
          </div>
        </template>
        <empty-box v-else text="暂无消息内容" />
      </div>
    </div>
  </t-drawer>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { EllipsisIcon, FileIcon, SearchIcon, TimeIcon, ViewListIcon, ViewModuleIcon } from "tdesign-icons-vue-next";
import { inbox, loadInbox, markRead, unreadCount } from "../messages.js";
import { soon } from "../session.js";
import { avatarColor, relativeText } from "../labels.js";
import EmptyBox from "./EmptyBox.vue";

const props = defineProps({ visible: Boolean });
const emit = defineEmits(["close"]);
const router = useRouter();
const tab = ref("unread");
const keyword = ref("");
const current = ref(null);
const tabList = computed(() => [["unread", `未读 (${unreadCount.value})`], ["all", "消息"], ["notice", "公告 (0)"]]);
const shown = computed(() => {
  if (tab.value === "notice") return [];
  // The message being read stays listed until the tab changes, as in the legacy message center.
  const list = tab.value === "unread" ? inbox.items.filter((item) => !item.read || item === current.value) : inbox.items;
  const word = keyword.value.trim().toLowerCase();
  return word ? list.filter((item) => item.title.toLowerCase().includes(word)) : list;
});

watch(() => props.visible, (visible) => {
  if (visible) {
    current.value = null;
    loadInbox();
  }
});

function open(item) {
  current.value = item;
  markRead(item);
}

function markAll() {
  inbox.items.forEach(markRead);
}

function go(item) {
  emit("close");
  router.push(item.link);
}
</script>
