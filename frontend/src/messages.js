import { computed, reactive } from "vue";
import { api } from "./api.js";
import { session } from "./session.js";

// The backend has no notification store yet. Messages are derived from the tickets waiting on the
// signed-in user (scope=todo); read marks are kept per browser and reset whenever the ticket changes.
export const inbox = reactive({ items: [], loaded: false });

const storageKey = () => `it-admin-read:${session.user?.id}`;
const readMarks = () => new Set(JSON.parse(localStorage.getItem(storageKey()) || "[]"));
const mark = (ticket) => `${ticket.id}:${ticket.version}`;

export async function loadInbox() {
  if (!session.user) return;
  try {
    const tickets = (await api("/api/v1/tickets?scope=todo&limit=50")).items;
    const read = readMarks();
    inbox.items = tickets.map((ticket) => ({ ...describe(ticket), ticket, read: read.has(mark(ticket)) }));
    inbox.loaded = true;
  } catch {
    // The bell keeps the previous list when polling fails.
  }
}

export function markRead(item) {
  const read = readMarks();
  read.add(mark(item.ticket));
  localStorage.setItem(storageKey(), JSON.stringify([...read].slice(-500)));
  item.read = true;
}

export const unreadCount = computed(() => inbox.items.filter((item) => !item.read).length);

function describe(ticket) {
  const head = `${ticket.id} ${ticket.title}`;
  if (ticket.status === "awaiting_confirmation") {
    return {
      title: `您的服务单已解决，请确认:${head}`,
      sender: ticket.assignee_name || "IT工程师",
      lines: [`${ticket.assignee_name || "IT工程师"}已提交解决方案：`, `事件单：${head}`],
      link: `/tickets/${encodeURIComponent(ticket.id)}`,
    };
  }
  const action = { pending_assignment: "待分派", pending_acceptance: "待处理", in_progress: "处理中" }[ticket.status] || "待处理";
  return {
    title: `有新的事件单${action}:${head}`,
    sender: ticket.submitter_name || ticket.submitter_id,
    lines: [`${ticket.submitter_name || ticket.submitter_id}提交了新的事件单：`, `事件单：${head}`, `描述：${ticket.description}`],
    link: `/workspace/tickets/${encodeURIComponent(ticket.id)}`,
  };
}
