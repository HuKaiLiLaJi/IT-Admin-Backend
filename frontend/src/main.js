import { createApp } from "vue";
import TDesign from "tdesign-vue-next";
import "tdesign-vue-next/es/style/index.css";
import "./styles.css";
import App from "./App.vue";
import router from "./router.js";
import { setUnauthorizedHandler } from "./api.js";

setUnauthorizedHandler(() => router.replace("/login"));

createApp(App).use(TDesign).use(router).mount("#app");
