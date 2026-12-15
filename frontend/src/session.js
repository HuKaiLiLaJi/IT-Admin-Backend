import { reactive } from "vue";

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
export const isStaff = () => ["handler", "manager"].some(hasRole);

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
// Each page set (desktop, mobile) shows the notice with its own component library.
let notice = () => {};
export const setNotice = (show) => { notice = show; };
export const soon = (name) => notice(`${name}暂未开放`);

// The server sends "/" to the desktop or mobile pages by device unless the visitor has chosen one (UI_COOKIE in app/main.py).
export function chooseUi(ui) {
  document.cookie = `it_admin_ui=${ui}; path=/; max-age=31536000; samesite=lax`;
}

// Opening the mobile pages directly drops an earlier choice of the desktop pages.
export function clearUiChoice() {
  if (/(^|;\s*)it_admin_ui=web/.test(document.cookie)) document.cookie = "it_admin_ui=; path=/; max-age=0; samesite=lax";
}
