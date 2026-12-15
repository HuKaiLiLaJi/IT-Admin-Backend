// Display names follow the legacy IT service platform; the two "新建" states are told apart.
export const statusNames = {
  pending_assignment: "新建（待分派）", pending_acceptance: "新建（待接单）", in_progress: "处理中",
  awaiting_confirmation: "已解决", closed: "已关闭", cancelled: "已取消",
};
export const statusFilters = [
  ["新建", ["pending_assignment", "pending_acceptance"]], ["新建（待分派）", ["pending_assignment"]],
  ["新建（待接单）", ["pending_acceptance"]], ["处理中", ["in_progress"]],
  ["已解决", ["awaiting_confirmation"]], ["已关闭", ["closed"]], ["已取消", ["cancelled"]],
];
export const urgencyNames = { MORE_HIGH: "最紧急", HIGH: "高", MEDIUM: "中", LOW: "低" };
export const roleNames = {
  submitter: "提单人", handler: "IT工程师", manager: "管理者", config_admin: "配置管理员",
};
export const sourceNames = { active: "员工评价", automatic: "到期自动好评" };
export const decisionNames = { pending: "待审批", approved: "已批准", rejected: "已驳回", superseded: "工单已结束" };
export const locations = ["澳洲", "北亚", "西亚", "南亚", "中亚", "日韩", "东南亚", "非洲", "南美", "北美", "欧洲", "杭州", "桐庐"];

// Legacy step bar: 新建 → 处理 → 解决 → 关闭.
export const stepNames = ["新建", "处理", "解决", "关闭"];
export function stepIndex(status) {
  return { pending_assignment: 0, pending_acceptance: 0, in_progress: 1, awaiting_confirmation: 2, closed: 4 }[status] ?? 0;
}

const formatter = new Intl.DateTimeFormat("zh-CN", {
  timeZone: "Asia/Shanghai", year: "numeric", month: "2-digit", day: "2-digit",
  hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false,
});
export function timeText(seconds, withSeconds = false) {
  if (seconds == null) return "";
  const p = Object.fromEntries(formatter.formatToParts(new Date(seconds * 1000)).map((part) => [part.type, part.value]));
  return `${p.year}-${p.month}-${p.day} ${p.hour}:${p.minute}${withSeconds ? `:${p.second}` : ""}`;
}
export function relativeText(seconds) {
  if (seconds == null) return "";
  const diff = Math.max(0, Date.now() / 1000 - seconds);
  if (diff < 60) return "刚刚";
  if (diff < 3600) return `${Math.floor(diff / 60)} 分钟前`;
  if (diff < 86400) return `${Math.floor(diff / 3600)} 小时前`;
  if (diff < 86400 * 30) return `${Math.floor(diff / 86400)} 天前`;
  return timeText(seconds).slice(0, 10);
}
// SLA figures in the legacy "8时0分" form.
export function clockText(seconds) {
  const minutes = Math.max(0, Math.round(seconds / 60));
  const hours = Math.floor(minutes / 60);
  return hours ? `${hours}时${minutes % 60}分` : `${minutes}分`;
}
// Attachment badge as in the legacy pages: a coloured tile with the type's initial (the xlsx tile is green "X").
const fileKinds = [
  [/^xlsx?$|^csv$/, "X", "#3fd08f"], [/^docx?$/, "W", "#3a7cf6"], [/^pptx?$/, "P", "#f5823b"], [/^pdf$/, "P", "#f2545b"],
  [/^(png|jpe?g|gif|bmp|webp)$/, "图", "#8e56f5"], [/^(zip|rar|7z)$/, "Z", "#f5b83b"],
];
export function fileKind(name = "") {
  const extension = (name.split(".").pop() || "").toLowerCase();
  const [, letter, color] = fileKinds.find(([pattern]) => pattern.test(extension)) || [null, extension.slice(0, 1).toUpperCase() || "F", "#86909c"];
  return { letter, color };
}
export const fileSize = (bytes) => bytes < 1024 * 1024 ? `${Math.max(0.1, bytes / 1024).toFixed(1)} KB` : `${(bytes / 1048576).toFixed(1)} MB`;

const palette = ["#2b6cf6", "#8e56f5", "#f59a23", "#20b183", "#f2637b", "#3aa6f5"];
export function avatarColor(name = "") {
  let hash = 0;
  for (const char of name) hash = (hash * 31 + char.charCodeAt(0)) >>> 0;
  return palette[hash % palette.length];
}
