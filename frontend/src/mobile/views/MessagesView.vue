<template>
  <div class="m-white">
    <van-tabs v-model:active="tab" :line-width="40">
      <van-tab name="unread"><template #title><van-badge :content="unreadCount || ''" :show-zero="false">未读</van-badge></template></van-tab>
      <van-tab name="all"><template #title><van-badge :content="unreadCount || ''" :show-zero="false">消息</van-badge></template></van-tab>
      <van-tab name="notice" title="公告" />
    </van-tabs>
    <template v-if="tab !== 'notice'">
      <div class="m-msg-bar">
        <span>{{ tab === "unread" ? `未读消息 ${unreadCount} 条` : `全部消息 ${inbox.items.length} 条` }}</span>
        <button v-if="unreadCount" type="button" @click="readAll">全部已读</button>
      </div>
      <div v-for="item in shown" :key="item.ticket.id + item.ticket.version" class="m-msg" :class="{ read: item.read }" @click="open(item)">
        <span class="m-msg-icon"><van-icon name="description" /><i v-if="!item.read" /></span>
        <div class="m-msg-main">
          <div class="m-msg-top"><span>{{ item.title }}</span><small>{{ shortTime(item.ticket.updated_at || item.ticket.created_at) }}</small></div>
          <div class="m-msg-sub">您好！{{ item.lines.join(" ") }}</div>
        </div>
      </div>
      <div v-if="inbox.loaded && shown.length" class="m-end">— 没有更多内容了 —</div>
      <van-empty v-else-if="inbox.loaded" image-size="100" description="暂无消息" />
    </template>
    <van-empty v-else image-size="100" description="暂无公告" />
  </div>
</template>

<script setup>
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import { inbox, markRead, unreadCount } from "../../messages.js";
import { timeText } from "../../labels.js";

// Messages are the tickets waiting on the user, as on the desktop bell; read marks are shared per browser.
const router = useRouter();
const tab = ref("unread");
const shown = computed(() => (tab.value === "unread" ? inbox.items.filter((item) => !item.read) : inbox.items));

function shortTime(seconds) {
  const text = timeText(seconds);
  return text.slice(0, 10) === timeText(Date.now() / 1000).slice(0, 10) ? text.slice(11) : text.slice(5, 10);
}

function open(item) {
  markRead(item);
  router.push(`/tickets/${encodeURIComponent(item.ticket.id)}`);
}

function readAll() {
  for (const item of inbox.items.filter((entry) => !entry.read)) markRead(item);
}
</script>
