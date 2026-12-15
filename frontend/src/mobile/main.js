import { createApp } from "vue";
import Vant, { showToast } from "vant";
import "vant/lib/index.css";
import "./styles.css";
import App from "./App.vue";
import router from "./router.js";
import { loadSession, setUnauthorizedHandler } from "../api.js";
import { clearSession, clearUiChoice, session, setNotice, storedToken } from "../session.js";

clearUiChoice();
setUnauthorizedHandler(() => router.replace("/login"));
setNotice((text) => showToast(text));

// Restore a kept sign-in (same tab, also when arriving from the desktop pages) before the first navigation guard.
async function restoreSession() {
  const token = storedToken();
  if (!token) return;
  session.token = token;
  try {
    await loadSession();
  } catch {
    clearSession();
  }
}

restoreSession().finally(() => createApp(App).use(Vant).use(router).mount("#app"));
