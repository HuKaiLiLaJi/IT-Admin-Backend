<template>
  <div class="detail-page">
    <div class="detail-bar">
      <span class="detail-bar-title">单据详情</span>
      <span class="detail-bar-actions" v-if="ticket">
        <t-button v-for="item in actions" :key="item.key" class="op-btn" :class="{ danger: item.danger }" @click="run(item)">
          <template #icon><component :is="item.icon" /></template>{{ item.label }}
        </t-button>
        <t-button class="op-btn" @click="soon('单据字段修改')"><template #icon><save-icon /></template>保存</t-button>
        <t-dropdown :options="moreOptions" trigger="click" placement="bottom-right" @click="({ value }) => runMore(value)">
          <t-button class="op-btn square"><ellipsis-icon /></t-button>
        </t-dropdown>
      </span>
    </div>

    <t-loading v-if="!ticket && !failed" class="detail-loading" text="正在加载…" />
    <empty-box v-else-if="failed" :text="failed" />

    <div v-else class="detail-columns">
      <div class="detail-main">
        <div v-show="showSteps" class="detail-steps">
          <div v-for="(name, index) in stepNames" :key="name" class="step" :class="stepState(index)">
            <span class="step-dot"><check-icon v-if="stepState(index) === 'done'" /><template v-else>{{ index + 1 }}</template></span>
            <span class="step-name">{{ name }}</span>
            <span v-if="index < stepNames.length - 1" class="step-line" />
          </div>
        </div>
        <span class="steps-toggle" @click="showSteps = !showSteps"><caret-down-small-icon :class="{ flipped: !showSteps }" /></span>

        <div class="detail-scroll">
          <div class="title-row">
            <star-icon class="title-star" @click="soon('收藏')" />
            <span class="title-no">{{ ticket.id }}</span>
            <span class="title-text">{{ ticket.title }}</span>
          </div>
          <div class="meta-row">
            <span>状态：<status-tag :status="ticket.status" /></span>
            <span>提单人：<person-chip :name="person(ticket.submitter_id)" /><chat-bubble-smile-icon class="meta-chat" title="企微会话" @click="soon('企微会话')" /></span>
            <span v-if="mode === 'workspace'">紧急度：<span class="urgency-box">{{ urgencyNames[ticket.urgency] || "中" }}</span></span>
            <span>提单时间：<time-filled-icon class="meta-clock" /><span class="meta-value">{{ relativeText(ticket.created_at) }}</span></span>
          </div>
          <div class="desc-box">
            <div v-if="ticket.description">{{ ticket.description }}</div>
            <div v-if="ticket.files.length" class="desc-files">
              <span v-for="file in ticket.files" :key="file.file_id" class="desc-file" @click="download(file)">
                <span class="file-badge small" :style="{ background: fileKind(file.file_name).color }">{{ fileKind(file.file_name).letter }}</span>{{ file.file_name }}<span class="file-size">({{ fileSize(file.size) }})</span>
              </span>
            </div>
          </div>

          <div v-if="pendingCancellation" class="notice-box warning">
            提单人已申请撤销：{{ pendingCancellation.reason }}（{{ timeText(pendingCancellation.requested_at) }}），等待当前处理人审批。
          </div>
          <div v-if="ticket.status === 'cancelled'" class="notice-box">此单据已取消（{{ timeText(ticket.cancelled_at) }}）。</div>

          <div class="solution-card">
            <div class="solution-title">解决方案</div>
            <template v-if="latestResult">
              <div class="prose">{{ latestResult.content }}</div>
              <div class="solution-meta">
                {{ person(latestResult.handler_id) }}更新于 {{ timeText(latestResult.submitted_at, true) }}
                <template v-if="ticket.results.length > 1"> · 第 {{ latestResult.round }} 轮</template>
                <template v-if="latestResult.confirmation === 'unresolved'"> · 已被驳回</template>
              </div>
            </template>
            <div v-else class="solution-empty">暂无内容</div>
          </div>

          <div class="section-title">提单人信息</div>
          <div class="field-grid two">
            <legacy-field label="提单人" required :value="person(ticket.submitter_id)" />
            <legacy-field label="提单人部门" help :value="ticket.department" />
            <legacy-field label="提单人邮箱" :value="ticket.email" />
            <legacy-field label="提单人Base地" :value="ticket.location" />
          </div>
          <div class="section-title">提报信息</div>
          <div class="field-grid">
            <legacy-field label="IT工程师" :value="ticket.assignee_name || ''" />
            <legacy-field label="运维系统" required :value="ticket.system || ticket.service_system_id" />
            <legacy-field label="标题" required :value="ticket.title" />
            <legacy-field label="描述" multiline :value="ticket.description" />
            <div class="legacy-field">
              <label class="legacy-label">相关文档附件</label>
              <div class="legacy-files">
                <span v-for="file in ticket.files" :key="file.file_id" class="file-link" @click="download(file)">
                  <attach-icon />{{ file.file_name }}<span class="file-size">{{ fileSize(file.size) }}</span>
                </span>
              </div>
            </div>
          </div>

          <div class="section-title clickable" @click="showReplies = !showReplies">回复<caret-down-small-icon :class="{ flipped: !showReplies }" /></div>
          <template v-if="showReplies">
            <div v-for="reply in replies" :key="reply.id" class="reply">
              <person-chip :name="person(reply.actor_id)" />
              <span class="reply-kind">{{ reply.action === "note_added" ? "处理备注" : "补充说明" }}</span>
              <span class="reply-time">{{ timeText(reply.created_at, true) }}</span>
              <div class="prose reply-text">{{ reply.note }}</div>
            </div>
            <div v-if="replyAction" class="add-reply" @click="run(replyAction)"><add-icon />添加回复</div>
            <empty-box v-if="!replies.length" small text="" />
          </template>
        </div>
      </div>

      <nav class="side-rail">
        <span v-for="item in railItems" :key="item.key" class="side-rail-item" :class="{ active: panel === item.key }" @click="panel = item.key">
          <component :is="item.icon" /><span>{{ item.label }}</span>
        </span>
      </nav>

      <aside class="side-panel">
        <template v-if="panel === 'info'">
          <template v-for="section in infoSections" :key="section.title">
            <div class="section-title clickable" @click="toggleSection(section.title)">
              {{ section.title }}<caret-down-small-icon v-if="mode === 'workspace'" :class="{ flipped: closedSections.has(section.title) }" />
            </div>
            <div v-show="!closedSections.has(section.title)" class="field-grid side">
              <legacy-field
                v-for="[label, value, extra] in section.rows" :key="label" :label="label" :value="value"
                :suffix="extra"
              />
            </div>
          </template>
        </template>

        <template v-else-if="panel === 'people'">
          <div class="panel-head">参与人/组<span class="panel-tools"><span class="square-btn" @click="soon('参与人搜索')"><search-icon /></span></span></div>
          <div class="people-count">当前参与人：{{ participants.length }}<span>当前参与组：{{ ticket.group_name ? 1 : 0 }}</span></div>
          <div v-for="item in participants" :key="item.id" class="people-row">
            <person-chip :name="item.name" /><span class="people-mail">{{ item.email }}</span>
          </div>
          <div v-if="ticket.group_name" class="people-row group"><usergroup-icon />{{ ticket.group_name }}</div>
        </template>

        <template v-else-if="panel === 'related'">
          <div class="panel-head">关联单据<span class="panel-tools">
            <span class="square-btn" @click="soon('添加关联')"><add-circle-icon /></span>
            <span class="square-btn" @click="soon('关联单据搜索')"><search-icon /></span>
          </span></div>
          <div v-if="ticket.previous_ticket_id" class="related-row" @click="router.push(`${base}/${encodeURIComponent(ticket.previous_ticket_id)}`)">
            <file-icon />{{ ticket.previous_ticket_id }}<span class="related-kind">原工单（再次报障）</span>
          </div>
          <empty-box v-else text="暂无关联单据"><t-button theme="primary" @click="soon('添加关联')">添加关联</t-button></empty-box>
        </template>

        <template v-else-if="panel === 'sla'">
          <div class="panel-head">SLA<span class="panel-tools">
            <t-button class="op-btn" @click="soon('SLA 筛选')">有效<caret-down-small-icon /></t-button>
            <span class="square-btn" @click="soon('SLA 切换')"><swap-icon /></span>
            <span class="square-btn" @click="soon('SLA 搜索')"><search-icon /></span>
            <span class="square-btn" title="刷新" @click="loadSla"><refresh-icon /></span>
          </span></div>
          <div v-if="sla?.enabled" class="sla-card">
            <div class="sla-card-head">优先级-{{ urgencyNames[ticket.urgency] || "中" }}<span class="sla-more" @click="slaDetail = !slaDetail">查看详情 <chevron-right-double-icon /></span></div>
            <div v-for="[key, label] in [['response', '响应'], ['resolution', '解决']]" :key="key" class="sla-row">
              <div class="sla-line">
                <span class="sla-kind" :class="key">{{ label }}</span>
                <span class="sla-used">已消耗{{ clockText(sla[key].elapsed_seconds) }}/期限{{ clockText(sla[key].limit_seconds) }}</span>
                <span class="sla-state" :class="slaState(sla[key]).tone"><check-circle-filled-icon v-if="slaState(sla[key]).tone === 'ok'" />{{ slaState(sla[key]).label }}</span>
              </div>
              <div class="sla-deadline">截止时间：{{ timeText(sla[key].deadline_at, true) || "—" }}</div>
              <div v-if="slaDetail" class="sla-deadline">
                计时状态：{{ { running: "计时中", paused: "暂停计时", completed: "已完成", cancelled: "已冻结" }[sla[key].state] || sla[key].state }}
                <template v-if="['running', 'paused'].includes(sla[key].state)"> · 剩余 {{ clockText(Math.max(0, sla[key].remaining_seconds)) }}</template>
              </div>
            </div>
            <div v-if="slaDetail" class="sla-foot">7×24 小时连续计时，统计截至 {{ timeText(sla.as_of, true) }}</div>
          </div>
          <empty-box v-else text="此单据创建于 SLA 启用前，不计时效" />
        </template>

        <template v-else-if="panel === 'worklog'">
          <div class="panel-head">工时<span class="panel-tools">
            <span class="seg"><span class="seg-item active">列表视图</span><span class="seg-item" @click="soon('工时图表视图')">图表视图</span></span>
            <t-button class="op-btn" @click="soon('工时筛选')">处理人<caret-down-small-icon /></t-button>
            <span class="square-btn" @click="soon('工时搜索')"><search-icon /></span>
          </span></div>
          <empty-box text="暂无工时记录" />
        </template>

        <template v-else-if="panel === 'files'">
          <div class="panel-head">附件清单<span class="panel-tools">
            <span class="square-btn" :title="pickedFiles.length ? '下载所选' : '全部下载'" @click="downloadPicked"><download-icon /></span>
            <span class="square-btn" @click="soon('附件搜索')"><search-icon /></span>
          </span></div>
          <template v-if="ticket.files.length">
            <t-checkbox class="attach-all" :checked="allFilesPicked" :indeterminate="pickedFiles.length > 0 && !allFilesPicked"
              @change="(checked) => (pickedFiles = checked ? ticket.files.map((file) => file.file_id) : [])">全选</t-checkbox>
            <t-checkbox-group v-model="pickedFiles" class="attach-list">
              <div v-for="file in ticket.files" :key="file.file_id" class="attach-row">
                <t-checkbox :value="file.file_id" />
                <span class="file-badge" :style="{ background: fileKind(file.file_name).color }">{{ fileKind(file.file_name).letter }}</span>
                <div class="attach-row-main">
                  <div class="attach-row-name" @click="download(file)">{{ file.file_name }}</div>
                  <div class="attach-row-meta">{{ fileSize(file.size) }} 附件 {{ person(ticket.submitter_id) }} {{ timeText(file.created_at, true) }}</div>
                </div>
              </div>
            </t-checkbox-group>
          </template>
          <empty-box v-else />
        </template>

        <template v-else-if="panel === 'history'">
          <div class="panel-head">动态记录<caret-down-small-icon class="sort-icon" :class="{ flipped: oldestFirst }" @click="oldestFirst = !oldestFirst" />
            <span class="panel-tools">
              <t-button class="op-btn" @click="soon('动态筛选')">动态记录<caret-down-small-icon /></t-button>
              <span class="square-btn" @click="soon('动态搜索')"><search-icon /></span>
            </span>
          </div>
          <div class="timeline">
            <div v-for="event in timeline" :key="event.key" class="timeline-item">
              <span class="timeline-avatar" :style="{ background: avatarColor(event.actor) }">{{ event.actor.slice(0, 1) }}</span>
              <div class="timeline-main">
                <div class="timeline-head"><span><b>{{ event.actor }}</b>&nbsp;&nbsp;{{ event.title }}</span><span class="timeline-time">{{ timeText(event.time, true) }}</span></div>
                <div v-if="event.lines.length" class="timeline-box">
                  <div v-for="line in event.lines" :key="line[0] + line[1]"><span class="timeline-key">{{ line[0] }}</span>{{ line[1] }}</div>
                </div>
              </div>
            </div>
          </div>
        </template>

        <template v-else-if="panel === 'evaluation'">
          <div class="section-title">评价</div>
          <div class="field-grid side">
            <div class="legacy-field">
              <label class="legacy-label">服务满意度</label>
              <t-rate v-model="rating.stars" :disabled="!canEvaluate" :count="5" size="24px" />
            </div>
            <div class="legacy-field">
              <label class="legacy-label">留言</label>
              <t-textarea v-model="rating.reason" :disabled="!canEvaluate" :maxlength="10000" :autosize="{ minRows: 5, maxRows: 10 }"
                :placeholder="canEvaluate ? '三星及以下请填写留言' : ''" />
            </div>
            <div class="legacy-field" v-if="canEvaluate">
              <label class="legacy-label" />
              <t-button theme="primary" :loading="busy" @click="submitEvaluation">{{ ticket.evaluation ? "修改评价" : "提交评价" }}</t-button>
            </div>
          </div>
          <div class="panel-hint">
            <template v-if="ticket.status !== 'closed'">单据关闭后由提单人评价。</template>
            <template v-else-if="ticket.evaluation?.source === 'automatic'">提单人未在期限内评价，系统已自动给出五星好评。</template>
            <template v-else>评价截止 {{ timeText(ticket.evaluation_deadline_at) }}，{{ ticket.evaluation_locked ? "已锁定" : "截止前可修改" }}。</template>
          </div>
        </template>

        <template v-else-if="panel === 'recommend'">
          <div class="panel-head">智能推荐</div>
          <t-input :value="ticket.title" readonly><template #prefix-icon><search-icon /></template></t-input>
          <div class="recommend-tabs"><span class="active">全部</span><span>知识中心</span><span>服务单</span></div>
          <empty-box text="智能推荐暂未开放" />
        </template>
      </aside>
    </div>
    <action-dialog :config="dialog" @close="dialog = null" />
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { MessagePlugin } from "tdesign-vue-next";
import {
  AddCircleIcon, AddIcon, AttachIcon, CaretDownSmallIcon, ChatBubbleSmileIcon, CheckCircleFilledIcon, CheckDoubleIcon, CheckIcon,
  ChevronRightDoubleIcon, DownloadIcon, EllipsisIcon, ErrorTriangleIcon, FileIcon, FilePasteIcon, HistoryIcon, InfoCircleFilledIcon,
  PlayCircleIcon, RefreshIcon, RollbackIcon, SaveIcon, SearchIcon, Share1Icon, StarIcon, SwapIcon, TimeFilledIcon,
  UserAddIcon, UsergroupIcon, AppIcon, CalendarIcon, AlarmIcon,
} from "tdesign-icons-vue-next";
import { api, downloadAttachment, ticketPath } from "../api.js";
import { hasRole, resetIntake, session, soon, tabs } from "../session.js";
import { loadInbox } from "../messages.js";
import { avatarColor, clockText, fileKind, fileSize, relativeText, statusNames, stepIndex, stepNames, timeText, urgencyNames } from "../labels.js";
import StatusTag from "../components/StatusTag.vue";
import ActionDialog from "../components/ActionDialog.vue";
import EmptyBox from "../components/EmptyBox.vue";
import LegacyField from "../components/LegacyField.vue";
import PersonChip from "../components/PersonChip.vue";

const props = defineProps({ mode: { type: String, default: "workspace" } });
const route = useRoute();
const router = useRouter();
const id = route.params.id;
const base = props.mode === "workspace" ? "/workspace/tickets" : "/tickets";
const ticket = ref(null);
const sla = ref(null);
const failed = ref("");
const candidates = ref([]);
const dialog = ref(null);
const pickedFiles = ref([]);
const allFilesPicked = computed(() => ticket.value.files.length > 0 && pickedFiles.value.length === ticket.value.files.length);
const busy = ref(false);
const showSteps = ref(true);
const showReplies = ref(true);
const slaDetail = ref(false);
const oldestFirst = ref(false);
const panel = ref("info");
const closedSections = ref(new Set());
const rating = reactive({ stars: 5, reason: "" });

const person = (userId) => (userId && (ticket.value?.people?.[userId] || (userId === session.user.id ? session.user.display_name : userId))) || "";
const own = computed(() => hasRole("submitter") && ticket.value?.submitter_id === session.user.id);
const isHandler = computed(() => hasRole("handler") && ticket.value?.assignee_id === session.user.id);
const isManager = computed(() => isManagerOf(ticket.value));
const pendingCancellation = computed(() => ticket.value?.cancellation_requests.find((item) => item.status === "pending"));
const latestResult = computed(() => ticket.value?.results.at(-1));
const replies = computed(() => ticket.value.history.filter((event) => ["supplement_added", "note_added"].includes(event.action) && event.note));
const canEvaluate = computed(() => own.value && ticket.value?.status === "closed" && !ticket.value.evaluation_locked);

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
    const tab = tabs[props.mode === "workspace" ? "workspace" : "portal"].find((item) => item.ticket === id);
    if (tab) tab.label = detail.title;
    loadSla();
  } catch (error) {
    failed.value = error.status === 404 ? "单据不存在，或不在当前账号的查看范围内" : error.message;
  }
}

function isManagerOf(detail) {
  return Boolean(detail) && hasRole("manager") && (session.user.group_scopes.manager || []).includes(detail.group_id);
}

async function loadSla() {
  try {
    sla.value = await api(`${ticketPath(id)}/sla`);
  } catch (error) {
    MessagePlugin.error(error.message);
  }
}

function stepState(index) {
  const t = ticket.value;
  if (t.status === "cancelled") return index === 0 ? "done" : "";
  const current = stepIndex(t.status);
  return index < current ? "done" : index === current ? "current" : "";
}

function toggleSection(title) {
  if (props.mode !== "workspace") return;
  const next = new Set(closedSections.value);
  if (next.has(title)) next.delete(title); else next.add(title);
  closedSections.value = next;
}

const railItems = computed(() => {
  const showEvaluation = props.mode === "workspace" || ticket.value?.status === "closed";
  const all = props.mode === "workspace"
    ? [["info", "事件详情", InfoCircleFilledIcon], ["people", "参与人", UsergroupIcon], ["related", "关联单据", FilePasteIcon],
      ["sla", "SLA", AlarmIcon], ["worklog", "工时", CalendarIcon], ["files", "附件", AttachIcon],
      ["history", "动态记录", HistoryIcon], ["evaluation", "评价", StarIcon], ["recommend", "智能推荐", AppIcon]]
    : [["info", "单据详情", InfoCircleFilledIcon], ["people", "参与人", UsergroupIcon], ["history", "动态记录", HistoryIcon],
      ["files", "附件清单", AttachIcon], ...(showEvaluation ? [["evaluation", "评价", StarIcon]] : [])];
  return all.map(([key, label, icon]) => ({ key, label, icon }));
});

const infoSections = computed(() => {
  const t = ticket.value;
  const handler = [["当前处理人", t.assignee_name || (t.status === "pending_assignment" ? "待分派" : ""), "info"],
    ...(t.auto_close_at ? [["自动关闭时间", timeText(t.auto_close_at)]] : [])];
  const submitter = [["提单人", person(t.submitter_id), props.mode === "portal" ? "info" : ""], ["提单人邮箱", t.email],
    ["提单人部门", t.department], ["提单人Base地", t.location]];
  if (props.mode === "portal") {
    return [
      { title: "处理信息", rows: handler },
      { title: "提报信息", rows: [["服务目录", "IT服务"], ["服务项", "IT服务提报"], ["单据类型", "事件单"]] },
      { title: "联系人信息", rows: submitter },
    ];
  }
  return [
    { title: "处理信息", rows: [...handler, ["处理组", t.group_name || t.group_id]] },
    { title: "单据分析", rows: [["服务目录", "IT服务"], ["服务项", "IT服务提报"], ["运维系统", t.system || t.service_system_id],
      ["提单时间", timeText(t.created_at, true)], ["单据类型", "事件单"], ["紧急度", urgencyNames[t.urgency] || "中", "search"],
      ["问题分类", "", "select"]] },
    { title: "提单人信息", rows: submitter },
  ];
});

const participants = computed(() => {
  const t = ticket.value;
  const ids = [t.submitter_id, ...Object.keys(t.people || {})];
  return [...new Set(ids)].filter(Boolean).map((userId) => ({
    id: userId, name: person(userId), email: userId === t.submitter_id ? t.email || "" : "",
  }));
});

// Each action posts with the version on screen, so concurrent changes surface as a conflict.
function action(key, label, icon, path, fields = [], options = {}) {
  return {
    key, label, icon, danger: options.danger,
    config: {
      title: options.title || label, fields, message: options.message, confirm: options.confirm || "确定", width: options.width,
      danger: options.danger, validate: options.validate,
      run: options.run || (async (values) => {
        await send(path, { ...values, ...(options.body?.() || {}) }, options.method);
        MessagePlugin.success(`${label}成功`);
      }),
    },
  };
}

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
    if (done && failed.value) leave();
  }
}

// After an engineer hands a ticket on it is no longer theirs to see: close its tab instead of showing "not found".
function leave() {
  const list = tabs[props.mode === "workspace" ? "workspace" : "portal"];
  const index = list.findIndex((item) => item.ticket === id);
  if (index >= 0) list.splice(index, 1);
  router.push(list[Math.min(Math.max(index, 0), list.length - 1)]?.path || (props.mode === "workspace" ? "/workspace" : "/tickets"));
}

const reason = (label = "原因") => ({ name: "reason", label, placeholder: "请填写原因" });
const handlerOptions = (excludeCurrent) => candidates.value
  .filter((user) => !excludeCurrent || user.id !== ticket.value.assignee_id).map((user) => [user.id, user.display_name]);

function transfer() {
  const options = handlerOptions(true);
  // Legacy wording: the person picked becomes the "当前处理人", and the ticket waits for them to start.
  const fields = [{ name: "assignee_id", label: "当前处理人", options }, { name: "reason", label: "转交说明" }];
  // As in the legacy portal, the engineer hands the ticket straight to a colleague; a manager reassigns it.
  return action("transfer", "转交", Share1Icon, isHandler.value ? "transfers" : "reassignments", fields,
    { title: "请选择您要转交到的对象", width: "1200px" });
}

const actions = computed(() => {
  const t = ticket.value;
  const list = [];
  if (isManager.value && t.status === "pending_assignment") {
    const options = handlerOptions(false);
    list.push(options.length
      ? action("assign", "分派", UserAddIcon, "assignments", [{ name: "assignee_id", label: "IT工程师", options }])
      : { key: "assign", label: "分派", icon: UserAddIcon, run: () => MessagePlugin.warning("当前处理组没有可用的IT工程师") });
  }
  if (t.status === "pending_acceptance" && (isHandler.value || isManager.value)) {
    if (isHandler.value) list.push(action("accept", "开始处理", PlayCircleIcon, "accept", [], { message: "开始处理后，提单人将看到处理进展。" }));
    list.push(transfer());
  }
  if (t.status === "in_progress" && (isHandler.value || isManager.value)) {
    if (isHandler.value) list.push({ key: "hold", label: "暂挂", icon: ErrorTriangleIcon, run: () => soon("暂挂") });
    list.push(transfer());
    if (isHandler.value) {
      list.push(action("result", "提交解决方案", CheckDoubleIcon, "results",
        [{ name: "result", label: "解决方案", placeholder: "说明处理过程和结果，提交后由提单人确认" }],
        { title: "请确认是否要提交解决方案？", width: "800px" }));
    }
  }
  if (isHandler.value && pendingCancellation.value) {
    list.push(action("decision", "审批撤销", CheckIcon, `cancellation-requests/${encodeURIComponent(pendingCancellation.value.id)}/decision`, [
      { name: "decision", label: "审批结果", type: "radio", options: [["rejected", "驳回，继续处理"], ["approved", "批准撤销"]] },
      reason("审批意见"),
    ], { message: `撤销原因：${pendingCancellation.value.reason}`, confirm: "提交" }));
  }
  if (own.value && t.status === "awaiting_confirmation") {
    const body = () => ({ result_round: t.result_round });
    list.push(action("resolved", "确认可关闭", CheckIcon, "confirmations", [
      { name: "note", label: "备注", required: false, placeholder: "可选" },
    ], { body: () => ({ ...body(), outcome: "resolved" }), message: "确认问题已解决，单据将关闭。", confirm: "确认关闭" }));
    list.push(action("unresolved", "驳回解决方案", RollbackIcon, "confirmations", [
      { name: "note", label: "驳回原因", required: false, placeholder: "说明仍存在的问题，便于工程师继续处理" },
    ], {
      body: () => ({ ...body(), outcome: "unresolved" }), confirm: "驳回",
      message: `驳回后单据回到处理中。${t.auto_close_at ? `如不处理，系统将于 ${timeText(t.auto_close_at)} 按已解决自动关闭。` : ""}`,
    }));
  }
  return list;
});

const replyAction = computed(() => {
  const t = ticket.value;
  if (own.value && !["closed", "cancelled"].includes(t.status)) {
    return action("supplement", "添加回复", AddIcon, "supplements", [
      { name: "description", label: "回复内容", required: false, placeholder: "补充问题信息，原描述保留不变；可直接粘贴截图" },
      { name: "files", label: "附件", type: "files", required: false },
    ], {
      confirm: "提交",
      validate: (values, files) => !values.description?.trim() && !files.length ? "请填写回复内容或选择附件" : "",
      run: async (values, fileIds) => {
        await send("supplements", { description: values.description?.trim() || null, file_ids: fileIds });
        MessagePlugin.success("回复已提交");
      },
    });
  }
  if (isHandler.value && t.status === "in_progress") {
    return action("note", "添加回复", AddIcon, "notes", [{ name: "note", label: "回复内容", placeholder: "提单人可见" }], { confirm: "提交" });
  }
  return null;
});

const moreOptions = computed(() => {
  const t = ticket.value;
  const options = [{ content: "刷新", value: "refresh" }];
  if (own.value && !t.cancellation_requires_approval && ["pending_assignment", "pending_acceptance"].includes(t.status)) {
    options.push({ content: "撤销单据", value: "cancel" });
  }
  if (own.value && !pendingCancellation.value && t.cancellation_requires_approval
      && ["pending_acceptance", "in_progress", "awaiting_confirmation"].includes(t.status)) {
    options.push({ content: "申请撤销", value: "cancel-request" });
  }
  if (own.value && ["closed", "cancelled"].includes(t.status)) options.push({ content: "再次报障", value: "again" });
  return options;
});

function runMore(value) {
  if (value === "refresh") return load();
  if (value === "again") {
    resetIntake(id);
    return router.push({ path: "/catalog/it-service", query: { previous: id } });
  }
  if (value === "cancel") {
    return run(action("cancel", "撤销单据", null, "cancel", [reason("撤销原因")], { danger: true, message: "单据尚未开始处理，可直接撤销。" }));
  }
  return run(action("cancel-request", "申请撤销", null, "cancellation-requests", [reason("撤销原因")],
    { danger: true, message: "单据已进入处理，撤销需当前处理人审批。" }));
}

function run(item) {
  if (item.run) item.run();
  else dialog.value = item.config;
}

async function submitEvaluation() {
  if (rating.stars <= 3 && !rating.reason.trim()) return MessagePlugin.warning("三星及以下评价请填写留言");
  busy.value = true;
  try {
    await send("evaluation", { stars: rating.stars, reason: rating.reason.trim() || null }, "PUT");
    MessagePlugin.success("评价已保存");
  } catch (error) {
    MessagePlugin.error(error.message);
  } finally {
    busy.value = false;
  }
}

const timeline = computed(() => {
  const t = ticket.value;
  const titles = {
    created: "创建 单据", assigned: "分派", reassigned: "转交", transferred: "转交", returned: "退回", accepted: "开始处理",
    note_added: "添加回复", auto_closed: "自动关闭",
    result_submitted: "提交解决方案", confirmed_unresolved: "驳回解决方案", confirmed_resolved: "确认可关闭",
    cancelled: "撤销单据", cancellation_requested: "申请撤销", cancellation_approved: "批准撤销",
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
    events.push({ key: `e${item.id}`, actor: item.actor_id ? person(item.actor_id) : "系统", title: item.source === "automatic" ? "自动评价" : "评价",
      time: item.created_at, lines: [["服务满意度 ", `${item.stars} 星`], ...(item.reason ? [["留言：", item.reason]] : [])] });
  }
  events.sort((a, b) => b.time - a.time || b.key.localeCompare(a.key));
  return oldestFirst.value ? events.reverse() : events;
});

function slaState(clock) {
  if (clock.state === "cancelled") return { label: "已冻结", tone: "muted" };
  if (clock.breached) return { label: "超时", tone: "bad" };
  if (clock.state === "completed") return { label: "达标", tone: "ok" };
  if (clock.state === "paused") return { label: "暂停", tone: "muted" };
  return { label: "计时中", tone: "running" };
}

async function download(file) {
  try {
    await downloadAttachment(file);
  } catch (error) {
    MessagePlugin.error(error.message);
  }
}

// Downloads the ticked files, or every file when none is ticked.
async function downloadPicked() {
  if (!ticket.value.files.length) return MessagePlugin.info("暂无附件");
  const picked = ticket.value.files.filter((file) => pickedFiles.value.includes(file.file_id));
  for (const file of picked.length ? picked : ticket.value.files) await download(file);
}

watch(() => ticket.value?.status, () => {
  if (!railItems.value.some((item) => item.key === panel.value)) panel.value = "info";
});

onMounted(load);
</script>
