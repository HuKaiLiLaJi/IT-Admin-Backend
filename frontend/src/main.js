import { createApp } from "vue";
import TDesign, { MessagePlugin } from "tdesign-vue-next";
import "tdesign-vue-next/es/style/index.css";
import "./styles.css";
import App from "./App.vue";
import router from "./router.js";
import { loadSession, setUnauthorizedHandler } from "./api.js";
import { clearSession, session, setNotice, storedToken } from "./session.js";

setUnauthorizedHandler(() => router.replace("/login"));
setNotice((text) => MessagePlugin.info(text));

// Restore a kept sign-in before the router runs its first navigation guard.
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

restoreSession().finally(() => createApp(App).use(TDesign).use(router).mount("#app"));
