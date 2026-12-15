<template>
  <div :class="{ 'm-has-footer': ticket && bar.length }">
    <van-nav-bar v-if="failed" title="单据详情" left-arrow @click-left="back" />
    <van-loading v-if="!ticket && !failed" style="padding: 40vh 0; text-align: center" vertical>正在加载…</van-loading>
    <van-empty v-else-if="failed" image="error" :description="failed" />

    <template v-else>
      <div class="m-detail-head">
        <div class="m-detail-title"><span>{{ ticket.title }}</span><status-tag :status="ticket.status" /></div>
        <div class="m-detail-row"><span>单据编号:</span><span>{{ ticket.id }}</span></div>
        <div class="m-detail-row"><span>提单时间:</span><span>{{ timeText(ticket.created_at, true) }}</span></div>
        <div class="m-detail-row">
          <span>提单人:</span><span class="m-avatar" :style="{ background: avatarColor(submitterName) }">{{ submitterName.slice(0, 1) }}</span>{{ submitterName }}
        </div>
        <div class="m-detail-row"><span>紧急度:</span><span>{{ urgencyNames[ticket.urgency] || "中" }}</span></div>
      </div>

      <van-tabs v-model:active="panel" sticky :ellipsis="false" swipe-threshold="5" :line-width="40">
        <van-tab name="info" title="单据详情">
          <div v-if="pendingCancellation" class="m-notice">
            提单人已申请撤销：{{ pendingCancellation.reason }}（{{ timeText(pendingCancellation.requested_at) }}），等待当前处理人审批。
          </div>
          <div v-if="ticket.status === 'cancelled'" class="m-notice info">此单据已取消（{{ timeText(ticket.cancelled_at) }}）。</div>
          <div v-if="ticket.status === 'awaiting_confirmation' && ticket.auto_close_at" class="m-notice info">
            <template v-if="own">工程师已提交解决方案，请确认。</template><template v-else>等待提单人确认。</template>未处理时系统将于 {{ timeText(ticket.auto_close_at) }} 自动关闭。
          </div>

          <div class="m-section">
            <div class="m-section-title">提单人信息</div>
            <van-cell title="提单人" required><person-chip :name="submitterName" /></van-cell>
            <van-cell title="提单人邮箱" :value="ticket.email || ''" />
            <van-cell title="提单人部门" :value="ticket.department || ''" />
            <van-cell title="提单人Base地" :value="ticket.location || ''" />
          </div>

          <div class="m-section">
            <div class="m-section-title">提报信息</div>
            <van-cell title="IT工程师"><person-chip :name="ticket.assignee_name || ''" /></van-cell>
            <van-cell title="运维系统" required :value="ticket.system || ticket.service_system_id" />
            <van-cell title="标题" required :value="ticket.title" />
            <div class="m-cell-block"><div class="m-cell-label">描述</div><div class="m-cell-text">{{ ticket.description }}</div></div>
            <div class="m-cell-block">
              <div class="m-cell-label">相关文档附件</div>
              <div v-for="file in ticket.files" :key="file.file_id" class="m-file" @click="download(file)">
                <span class="m-file-icon" :style="{ background: fileKind(file.file_name).color }">{{ fileKind(file.file_name).letter }}</span>
                <div class="m-file-main"><div class="m-file-name">{{ file.file_name }}</div><div class="m-file-size">{{ fileSize(file.size) }}</div></div>
                <van-icon name="down" />
              </div>
            </div>
            <div v-if="latestResult" class="m-solution">
              <div class="m-cell-label">解决方案</div>
              <div class="m-cell-text">{{ latestResult.content }}</div>
              <div class="m-solution-meta">
                {{ person(latestResult.handler_id) }} 更新于 {{ timeText(latestResult.submitted_at, true) }}
                <template v-if="ticket.results.length > 1"> · 第 {{ latestResult.round }} 轮</template>
                <template v-if="latestResult.confirmation === 'unresolved'"> · 已被驳回</template>
              </div>
            </div>
          </div>

          <div class="m-section">
            <div class="m-section-title">处理信息</div>
            <van-cell title="当前处理组" :value="ticket.group_name || ticket.group_id || ''" />
            <van-cell title="当前处理人">
              <person-chip v-if="ticket.assignee_name" :name="ticket.assignee_name" />
              <span v-else>{{ ticket.status === "pending_assignment" ? "待分派" : "" }}</span>
            </van-cell>
          </div>

          <div class="m-section">
            <div class="m-section-title">问题分析</div>
            <van-cell title="服务目录" value="IT服务" />
            <van-cell title="服务项" value="IT服务提报" />
            <van-cell title="提单时间" :value="timeText(ticket.created_at, true)" />
            <van-cell title="单据类型" value="事件单" />
            <van-cell title="紧急度" :value="urgencyNames[ticket.urgency] || '中'" />
            <van-cell title="问题分类" value="" />
          </div>

          <div v-if="ticket.status === 'closed'" class="m-section">
            <div class="m-section-title">评价</div>
            <div class="m-rate">
              <div class="m-cell-label" style="margin-bottom: 6px">服务满意度</div>
              <van-rate v-model="rating.stars" :readonly="!canEvaluate" :count="5" size="26" color="#ffb400" void-color="#dcdee0" />
            </div>
            <van-field
              v-if="canEvaluate || rating.reason" v-model="rating.reason" label="留言" type="textarea" rows="3" autosize
              :readonly="!canEvaluate" :maxlength="10000" :placeholder="canEvaluate ? '三星及以下请填写留言' : ''"
            />
            <div class="m-hint">
              <template v-if="ticket.evaluation?.source === 'automatic'">提单人未在期限内评价，系统已自动给出五星好评。</template>
              <template v-else>评价截止 {{ timeText(ticket.evaluation_deadline_at) }}，{{ ticket.evaluation_locked ? "已锁定" : "截止前可修改" }}。</template>
            </div>
            <div v-if="canEvaluate" style="padding: 0 16px 16px; background: var(--m-readonly)">
              <van-button type="primary" block :loading="busy" @click="submitEvaluation">{{ ticket.evaluation ? "修改评价" : "提交评价" }}</van-button>
            </div>
          </div>
        </van-tab>

        <van-tab name="replies" title="回复沟通">
          <div class="m-panel">
            <div class="m-panel-head">回复<span class="m-link" @click="newestFirst = !newestFirst"><van-icon name="sort" />按回复时间{{ newestFirst ? "降序" : "升序" }}</span></div>
            <div v-for="reply in replies" :key="reply.id" class="m-reply">
              <div class="m-reply-head">
                <span class="m-avatar" :style="{ background: avatarColor(person(reply.actor_id)) }">{{ person(reply.actor_id).slice(0, 1) }}</span>
                {{ person(reply.actor_id) }}<span class="m-reply-kind">{{ reply.action === "note_added" ? "处理备注" : "补充说明" }}</span>
                <small>{{ timeText(reply.created_at, true) }}</small>
              </div>
              <div class="m-reply-text">{{ reply.note }}</div>
            </div>
            <van-empty v-if="!replies.length" image-size="100" description="暂无评论" />
          </div>
        </van-tab>

        <van-tab name="people" title="参与人">
          <div class="m-panel">
            <div class="m-panel-head">参与者<span class="m-counts"><span>当前参与人: {{ participants.length }}</span><span>当前参与组: {{ ticket.group_name ? 1 : 0 }}</span></span></div>
            <div v-for="item in participants" :key="item.id" class="m-person-row">
              <span class="m-avatar large" :style="{ background: avatarColor(item.name) }">{{ item.name.slice(0, 1) }}</span>
              <div><strong>{{ item.name }}</strong><small v-if="item.email">邮箱: {{ item.email }}</small></div>
            </div>
            <div v-if="ticket.group_name" class="m-person-row">
              <span class="m-avatar large" style="background: #2979ff"><van-icon name="friends-o" /></span>
              <div><strong>{{ ticket.group_name }}</strong><small>处理组</small></div>
            </div>
          </div>
        </van-tab>

        <van-tab name="history" title="动态记录">
          <div class="m-panel">
            <div class="m-panel-head">动态<span class="m-link" @click="oldestFirst = !oldestFirst">{{ oldestFirst ? "最早在前" : "最新在前" }}<van-icon name="arrow-down" /></span></div>
            <div class="m-timeline">
              <div v-for="event in timeline" :key="event.key" class="m-timeline-item">
                <span class="m-avatar" :style="{ background: avatarColor(event.actor) }">{{ event.actor.slice(0, 1) }}</span>
                <div class="m-timeline-main">
                  <div class="m-timeline-head"><span>{{ event.actor }} {{ event.title }}</span><small>{{ timeText(event.time, true) }}</small></div>
                  <div v-if="event.lines.length" class="m-timeline-box">
                    <div v-for="line in event.lines" :key="line[0] + line[1]"><em>{{ line[0] }}</em>{{ line[1] }}</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </van-tab>

        <van-tab name="worklog" title="工时">
          <div class="m-panel">
            <div class="m-panel-head">工时</div>
            <div class="m-worklog"><strong>预估工时</strong><span>预估总计工时 <b>0分钟</b></span></div>
            <div class="m-worklog"><strong>实际工时</strong><span>实际总计工时 <b>0分钟</b></span></div>
          </div>
        </van-tab>

        <van-tab name="sla" title="SLA">
          <div class="m-panel">
            <div class="m-panel-head">SLA<span class="m-link" @click="loadSla"><van-icon name="replay" />刷新</span></div>
            <div v-if="sla?.enabled" class="m-sla">
              <div class="m-sla-head">优先级-{{ urgencyNames[ticket.urgency] || "中" }}</div>
              <div v-for="[key, label] in [['response', '响应'], ['resolution', '解决']]" :key="key" class="m-sla-row">
                <div class="m-sla-line">
                  <span class="m-sla-kind" :class="key">{{ label }}</span>
                  <span>已消耗{{ clockText(sla[key].elapsed_seconds) }} / 期限{{ clockText(sla[key].limit_seconds) }}</span>
                  <span class="m-sla-state" :class="slaState(sla[key]).tone">{{ slaState(sla[key]).label }}</span>
                </div>
                <div class="m-sla-deadline">截止时间: {{ timeText(sla[key].deadline_at, true) || "—" }}</div>
              </div>
            </div>
            <van-empty v-else-if="sla" image-size="100" description="此单据创建于 SLA 启用前，不计时效" />
          </div>
        </van-tab>
      </van-tabs>

      <div v-if="replyAction && panel === 'replies'" class="m-fab light" @click="run(replyAction)"><van-icon name="chat-o" /></div>

      <nav v-if="bar.length" class="m-actions">
        <span v-for="item in bar" :key="item.key" class="m-action" :class="{ danger: item.danger }" @click="run(item)">
          <van-icon :name="item.icon" />{{ item.label }}
        </span>
      </nav>
      <van-action-sheet v-model:show="showMore" :actions="overflow.map((item) => ({ name: item.label, item, color: item.danger ? '#ee0a24' : undefined }))"
        cancel-text="取消" @select="(choice) => run(choice.item)" />
    </template>

    <action-sheet :config="dialog" @close="dialog = null" />
  </div>
</template>

<script setup>
import { computed, reactive, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { showFailToast, showSuccessToast, showToast } from "vant";
import { api, downloadAttachment, ticketPath } from "../../api.js";
import { hasRole, resetIntake, session, soon } from "../../session.js";
import { loadInbox } from "../../messages.js";
import { avatarColor, clockText, fileKind, fileSize, statusNames, timeText, urgencyNames } from "../../labels.js";
import StatusTag from "../components/StatusTag.vue";
import PersonChip from "../components/PersonChip.vue";
import ActionSheet from "../components/ActionSheet.vue";

const route = useRoute();
const router = useRouter();
const id = route.params.id;
const ticket = ref(null);
const sla = ref(null);
const failed = ref("");
const candidates = ref([]);
const dialog = ref(null);
const busy = ref(false);
const panel = ref("info");
const showMore = ref(false);
const newestFirst = ref(true);
const oldestFirst = ref(false);
const rating = reactive({ stars: 5, reason: "" });

const person = (userId) => (userId && (ticket.value?.people?.[userId] || (userId === session.user.id ? session.user.display_name : userId))) || "";
const submitterName = computed(() => ticket.value.submitter_name || person(ticket.value.submitter_id) || "");
const own = computed(() => hasRole("submitter") && ticket.value?.submitter_id === session.user.id);
const isHandler = computed(() => hasRole("handler") && ticket.value?.assignee_id === session.user.id);
const isManager = computed(() => isManagerOf(ticket.value));
const pendingCancellation = computed(() => ticket.value?.cancellation_requests.find((item) => item.status === "pending"));
const latestResult = computed(() => ticket.value?.results.at(-1));
const canEvaluate = computed(() => own.value && ticket.value?.status === "closed" && !ticket.value.evaluation_locked);
const replies = computed(() => {
  const list = ticket.value.history.filter((event) => ["supplement_added", "note_added"].includes(event.action) && event.note);
  return newestFirst.value ? [...list].reverse() : list;
});

function isManagerOf(detail) {
  return Boolean(detail) && hasRole("manager") && (session.user.group_scopes.manager || []).includes(detail.group_id);
}

function back() {
  if (window.history.length > 1) router.back();
  else router.replace("/home");
}

async function load() {
  try {
    const detail = await api(ticketPath(id));
    if (["pending_assignment", "pending_acceptance", "in_progress"].includes(detail.status)) {
      // The engineer holding the ticket may hand it to anyone; a manager picks within the group.
      if (hasRole("handler") && detail.assignee_id === session.user.id) {
        candidates.value = (await api("/api/v1/handlers")).items;
      } else if (isManagerOf(detail)) {
        candidates.value = (await api(`/api/v1/support-groups/${encodeURIComponent(detail.group_id)}/handlers`)).items;
      }
    }
    ticket.value = detail;
    rating.stars = detail.evaluation?.stars || 5;
    rating.reason = detail.evaluation?.reason || "";
    document.title = detail.title;
    loadSla();
  } catch (error) {
    failed.value = error.status === 404 ? "单据不存在，或不在当前账号的查看范围内" : error.message;
  }
}

async function loadSla() {
  try {
    sla.value = await api(`${ticketPath(id)}/sla`);
  } catch (error) {
    showFailToast(error.message);
  }
}

function slaState(item) {
  if (item.state === "cancelled") return { tone: "idle", label: "已冻结" };
  if (item.breached) return { tone: "bad", label: "超时" };
  if (item.state === "completed") return { tone: "", label: "达标" };
  if (item.state === "paused") return { tone: "idle", label: "暂停" };
  return { tone: item.remaining_seconds < item.limit_seconds * 0.2 ? "warn" : "", label: "计时中" };
}

const participants = computed(() => {
  const t = ticket.value;
  const ids = [t.submitter_id, ...Object.keys(t.people || {})];
  return [...new Set(ids)].filter(Boolean).map((userId) => ({
    id: userId, name: userId === t.submitter_id ? submitterName.value : person(userId), email: userId === t.submitter_id ? t.email || "" : "",
  }));
});

const timeline = computed(() => {
  const t = ticket.value;
  const titles = {
    created: "创建 单据", assigned: "分派", reassigned: "转交", transferred: "转交", returned: "退回", accepted: "开始处理",
    note_added: "添加回复", auto_closed: "自动关闭", result_submitted: "提交解决方案", confirmed_unresolved: "驳回解决方案",
    confirmed_resolved: "确认可关闭", cancelled: "撤销单据", cancellation_requested: "申请撤销", cancellation_approved: "批准撤销",
    cancellation_rejected: "驳回撤销", attachments_added: "追加附件", supplement_added: "添加回复",
  };
  const events = t.history.map((event) => {
    const lines = [];
    if (event.to_assignee_id !== event.from_assignee_id && event.to_assignee_id) lines.push(["当前处理人 变更为 ", person(event.to_assignee_id)]);
    if (event.from_status !== event.to_status) lines.push(["状态 变更为 ", statusNames[event.to_status]]);
    if (event.note) lines.push([event.action === "result_submitted" ? "解决方案：" : "说明：", event.note]);
    return { key: `h${event.id}`, actor: person(event.actor_id) || "系统", title: titles[event.action] || event.action, time: event.created_at, lines };
  });
  for (const item of t.evaluation_history) {
    events.push({
      key: `e${item.id}`, actor: item.actor_id ? person(item.actor_id) : "系统", title: item.source === "automatic" ? "自动评价" : "评价",
      time: item.created_at, lines: [["服务满意度 ", `${item.stars} 星`], ...(item.reason ? [["留言：", item.reason]] : [])],
    });
  }
  events.sort((a, b) => b.time - a.time || b.key.localeCompare(a.key));
  return oldestFirst.value ? events.reverse() : events;
});

// Each action posts with the version on screen, so concurrent changes surface as a conflict.
async function send(path, values, method = "POST") {
  let done = false;
  try {
    const result = await api(`${ticketPath(id)}/${path}`, { method, body: { expected_version: ticket.value.version, ...values } });
    done = true;
    return result;
  } catch (error) {
    if (error.status === 409) error.message = "单据已被其他人更新，页面已刷新为最新状态，请确认后重试";
    throw error;
  } finally {
    await load();
    loadInbox();
    // After an engineer hands a ticket on it is no longer theirs to see: return to the list instead of "not found".
    if (done && failed.value) router.replace("/tickets");
  }
}

function action(key, label, icon, path, fields = [], options = {}) {
  return {
    key, label, icon, danger: options.danger,
    config: {
      title: options.title || label, fields, message: options.message, confirm: options.confirm || "确定", danger: options.danger,
      validate: options.validate,
      run: options.run || (async (values) => {
        await send(path, { ...values, ...(options.body?.() || {}) }, options.method);
        showSuccessToast(`${label}成功`);
      }),
    },
  };
}

const reason = (label = "原因") => ({ name: "reason", label, placeholder: "请填写原因" });
const handlerOptions = (excludeCurrent) => candidates.value
  .filter((user) => !excludeCurrent || user.id !== ticket.value.assignee_id).map((user) => [user.id, user.display_name]);

function transfer() {
  // Legacy wording: the person picked becomes the "当前处理人", and the ticket waits for them to start.
  const fields = [{ name: "assignee_id", label: "当前处理人", options: handlerOptions(true) }, { name: "reason", label: "转交说明" }];
  // The engineer hands the ticket straight to a colleague; a manager reassigns it.
  return action("transfer", "转交", "share-o", isHandler.value ? "transfers" : "reassignments", fields, { title: "请选择您要转交到的对象" });
}

// Primary actions first; the bottom bar shows four and moves the rest under "更多".
const actions = computed(() => {
  const t = ticket.value;
  if (!t) return [];
  const list = [];
  if (isManager.value && t.status === "pending_assignment") {
    const options = handlerOptions(false);
    list.push(options.length
      ? action("assign", "分派", "friends-o", "assignments", [{ name: "assignee_id", label: "IT工程师", options }])
      : { key: "assign", label: "分派", icon: "friends-o", run: () => showToast("当前处理组没有可用的IT工程师") });
  }
  if (t.status === "pending_acceptance" && (isHandler.value || isManager.value)) {
    if (isHandler.value) list.push(action("accept", "开始处理", "aim", "accept", [], { message: "开始处理后，提单人将看到处理进展。" }));
    list.push(transfer());
  }
  // Legacy bar order while in progress: 暂挂 | 转交 | 提交解决方案 (转需求单 is left out).
  if (t.status === "in_progress" && (isHandler.value || isManager.value)) {
    if (isHandler.value) list.push({ key: "hold", label: "暂挂", icon: "warning-o", run: () => soon("暂挂") });
    list.push(transfer());
    if (isHandler.value) {
      list.push(action("result", "提交解决方案", "passed", "results",
        [{ name: "result", label: "解决方案", placeholder: "请输入" }], { title: "请确认是否要提交解决方案？" }));
    }
  }
  if (isHandler.value && pendingCancellation.value) {
    list.push(action("decision", "审批撤销", "todo-list-o", `cancellation-requests/${encodeURIComponent(pendingCancellation.value.id)}/decision`, [
      { name: "decision", label: "审批结果", type: "radio", options: [["rejected", "驳回，继续处理"], ["approved", "批准撤销"]] },
      reason("审批意见"),
    ], { message: `撤销原因：${pendingCancellation.value.reason}`, confirm: "提交" }));
  }
  if (own.value && t.status === "awaiting_confirmation") {
    const round = () => ({ result_round: t.result_round });
    list.push(action("resolved", "确认可关闭", "success", "confirmations", [
      { name: "note", label: "备注", required: false, placeholder: "可选" },
    ], { body: () => ({ ...round(), outcome: "resolved" }), message: "确认问题已解决，单据将关闭。", confirm: "确认关闭" }));
    list.push(action("unresolved", "驳回", "revoke", "confirmations", [
      { name: "note", label: "驳回原因", required: false, placeholder: "说明仍存在的问题，便于工程师继续处理" },
    ], {
      title: "驳回解决方案", body: () => ({ ...round(), outcome: "unresolved" }), confirm: "驳回",
      message: `驳回后单据回到处理中。${t.auto_close_at ? `如不处理，系统将于 ${timeText(t.auto_close_at)} 按已解决自动关闭。` : ""}`,
    }));
  }
  if (replyAction.value) list.push({ ...replyAction.value, key: "reply-bar" });
  if (own.value && !t.cancellation_requires_approval && ["pending_assignment", "pending_acceptance"].includes(t.status)) {
    list.push(action("cancel", "撤销", "delete-o", "cancel", [reason("撤销原因")], { title: "撤销单据", danger: true, message: "单据尚未开始处理，可直接撤销。" }));
  }
  if (own.value && !pendingCancellation.value && t.cancellation_requires_approval
      && ["pending_acceptance", "in_progress", "awaiting_confirmation"].includes(t.status)) {
    list.push(action("cancel-request", "申请撤销", "delete-o", "cancellation-requests", [reason("撤销原因")],
      { danger: true, message: "单据已进入处理，撤销需当前处理人审批。" }));
  }
  if (own.value && ["closed", "cancelled"].includes(t.status)) {
    list.push({ key: "again", label: "再次报障", icon: "replay", run: () => { resetIntake(id); router.push({ path: "/create", query: { previous: id } }); } });
  }
  return list;
});
const bar = computed(() => (actions.value.length > 4
  ? [...actions.value.slice(0, 3), { key: "more", label: "更多", icon: "ellipsis", run: () => { showMore.value = true; } }]
  : actions.value));
const overflow = computed(() => actions.value.slice(3));

const replyAction = computed(() => {
  const t = ticket.value;
  if (!t) return null;
  if (own.value && !["closed", "cancelled"].includes(t.status)) {
    return action("supplement", "回复", "chat-o", "supplements", [
      { name: "description", label: "回复内容", required: false, placeholder: "补充问题信息，原描述保留不变" },
      { name: "files", label: "附件", type: "files", required: false },
    ], {
      title: "添加回复", confirm: "提交",
      validate: (values, files) => (!values.description?.trim() && !files.length ? "请填写回复内容或选择附件" : ""),
      run: async (values, fileIds) => {
        await send("supplements", { description: values.description?.trim() || null, file_ids: fileIds });
        showSuccessToast("回复已提交");
      },
    });
  }
  if (isHandler.value && t.status === "in_progress") {
    return action("note", "回复", "chat-o", "notes", [{ name: "note", label: "回复内容", placeholder: "提单人可见" }], { title: "添加回复", confirm: "提交" });
  }
  return null;
});

function run(item) {
  showMore.value = false;
  if (item.run) item.run();
  else dialog.value = item.config;
}

async function download(file) {
  try {
    await downloadAttachment(file);
  } catch (error) {
    showFailToast(error.message);
  }
}

async function submitEvaluation() {
  if (rating.stars <= 3 && !rating.reason.trim()) return showToast("三星及以下评价请填写留言");
  busy.value = true;
  try {
    await send("evaluation", { stars: rating.stars, reason: rating.reason.trim() || null }, "PUT");
    showSuccessToast("评价已保存");
  } catch (error) {
    showFailToast(error.message);
  } finally {
    busy.value = false;
  }
}

load();
</script>
