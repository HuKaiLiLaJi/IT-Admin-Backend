import { createRouter, createWebHashHistory } from "vue-router";
import { session } from "../session.js";
import TabbarLayout from "./components/TabbarLayout.vue";
import LoginView from "./views/LoginView.vue";
import HomeView from "./views/HomeView.vue";
import TicketsView from "./views/TicketsView.vue";
import MessagesView from "./views/MessagesView.vue";
import MeView from "./views/MeView.vue";
import CatalogView from "./views/CatalogView.vue";
import KnowledgeView from "./views/KnowledgeView.vue";
import CreateView from "./views/CreateView.vue";
import SearchView from "./views/SearchView.vue";
import TicketDetailView from "./views/TicketDetailView.vue";

const detail = (to) => `/tickets/${encodeURIComponent(to.params.id)}`;

const router = createRouter({
  history: createWebHashHistory(),
  scrollBehavior: () => ({ top: 0 }),
  routes: [
    { path: "/login", component: LoginView, meta: { public: true } },
    {
      path: "/",
      component: TabbarLayout,
      children: [
        { path: "", redirect: "/home" },
        { path: "home", component: HomeView, meta: { tab: "home" } },
        { path: "tickets", component: TicketsView, meta: { tab: "tickets" } },
        { path: "messages", component: MessagesView, meta: { tab: "messages" } },
        { path: "me", component: MeView, meta: { tab: "me" } },
        { path: "catalog", component: CatalogView, meta: { tab: "home" } },
        { path: "knowledge", component: KnowledgeView, meta: { tab: "home" } },
      ],
    },
    { path: "/create", component: CreateView },
    { path: "/search", component: SearchView },
    { path: "/tickets/:id", component: TicketDetailView },
    // Routes of the desktop pages, reached from notifications or the "/" redirect on a phone.
    { path: "/workspace/tickets/:id", redirect: detail },
    { path: "/workspace/:rest(.*)*", redirect: "/home" },
    { path: "/catalog/it-service", redirect: (to) => ({ path: "/create", query: to.query }) },
    { path: "/catalog/:rest(.*)*", redirect: "/catalog" },
    { path: "/:pathMatch(.*)*", redirect: "/home" },
  ],
});

router.beforeEach((to) => {
  if (to.meta.public) return true;
  if (!session.token || !session.user) {
    const fromRoot = ["/", "/home"].includes(to.fullPath);
    return { path: "/login", query: fromRoot ? {} : { redirect: to.fullPath } };
  }
  return true;
});

export default router;
