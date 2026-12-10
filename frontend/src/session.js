import { reactive } from "vue";
import { MessagePlugin } from "tdesign-vue-next";

// The bearer token survives a reload of this tab (sessionStorage) and ends with the tab or on logout.
const TOKEN_KEY = "it-admin-token";
export const session = reactive({ token: null, user: null, systems: [] });

export function setToken(token) {
  session.token = token;
  try {
    sessionStorage.setItem(TOKEN_KEY, token);
  } catch {
    // Storage can be unavailable (private modes); the session then lasts until reload.
  }
}

export function storedToken() {
  try {
    return sessionStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

// The intake form keeps its draft while the page stays signed in, and is discarded on logout.
export const intake = reactive({ conversation: null, previousTicket: null, uploadedIds: [], files: [], form: emptyIntake() });

// Open page tabs of the portal ticket center and of the service workspace.
export const tabs = reactive({ portal: [], workspace: [] });

export function emptyIntake() {
  return { location: session.user?.location || "", service_system_id: undefined, assignee_id: undefined, title: "", description: "" };
}

export function resetIntake(previousTicket = null) {
  Object.assign(intake, { conversation: null, previousTicket, uploadedIds: [], files: [], form: emptyIntake() });
}

export const hasRole = (role) => Boolean(session.user?.roles.includes(role));
export const isStaff = () => ["dispatcher", "handler", "manager"].some(hasRole);

export function clearSession() {
  Object.assign(session, { token: null, user: null, systems: [] });
  try {
    sessionStorage.removeItem(TOKEN_KEY);
  } catch {
    // Nothing stored.
  }
  resetIntake();
  tabs.portal = [];
  tabs.workspace = [];
}

// Entries kept from the legacy platform whose functions this system does not provide yet.
export const soon = (name) => MessagePlugin.info(`${name}暂未开放`);
