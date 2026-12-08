import { createRouter, createWebHashHistory } from "vue-router";
import { session, hasRole, isStaff } from "./session.js";
import PortalLayout from "./components/PortalLayout.vue";
import WorkspaceLayout from "./components/WorkspaceLayout.vue";
import LoginView from "./views/LoginView.vue";
import HomeView from "./views/HomeView.vue";
import CatalogView from "./views/CatalogView.vue";
import ServiceFormView from "./views/ServiceFormView.vue";
import SubmittedView from "./views/SubmittedView.vue";
import TicketCenterView from "./views/TicketCenterView.vue";
import KnowledgeView from "./views/KnowledgeView.vue";
import WorkspaceHomeView from "./views/WorkspaceHomeView.vue";
import TicketDetailView from "./views/TicketDetailView.vue";
import StatisticsView from "./views/StatisticsView.vue";
import ExportView from "./views/ExportView.vue";

export const landing = () => (isStaff() ? "/workspace" : "/home");

const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: "/login", component: LoginView, meta: { public: true } },
    {
      path: "/",
      component: PortalLayout,
      children: [
        { path: "", redirect: () => landing() },
        { path: "home", component: HomeView, meta: { nav: "home" } },
        { path: "catalog", redirect: "/catalog/common" },
        { path: "catalog/it-service", component: ServiceFormView, meta: { nav: "catalog" } },
        { path: "catalog/it-service/submitted", component: SubmittedView, meta: { nav: "catalog" } },
        { path: "catalog/:section(common|drafts|favorites)", component: CatalogView, meta: { nav: "catalog" } },
        { path: "tickets", component: TicketCenterView, meta: { nav: "tickets" } },
        { path: "tickets/:id", component: TicketCenterView, meta: { nav: "tickets" } },
        { path: "knowledge", component: KnowledgeView, meta: { nav: "knowledge" } },
      ],
    },
    {
      path: "/workspace",
      component: WorkspaceLayout,
      meta: { staff: true },
      children: [
        { path: "", component: WorkspaceHomeView, meta: { rail: "home" } },
        { path: "tickets/:id", component: TicketDetailView, props: { mode: "workspace" }, meta: { rail: "home", tab: "ticket" } },
        { path: "statistics", component: StatisticsView, meta: { rail: "statistics", role: "manager", tab: "评价统计" } },
        { path: "export", component: ExportView, meta: { rail: "export", role: "manager", tab: "工单导出" } },
      ],
    },
    { path: "/:pathMatch(.*)*", redirect: "/" },
  ],
});

router.beforeEach((to) => {
  if (to.meta.public) return true;
  if (!session.token || !session.user) {
    // The root redirect is resolved before sign-in, so it must not pin the landing page.
    const fromRoot = to.fullPath === "/" || to.redirectedFrom?.path === "/";
    return { path: "/login", query: fromRoot ? {} : { redirect: to.fullPath } };
  }
  if (to.matched.some((record) => record.meta.staff) && !isStaff()) return "/home";
  if (to.meta.role && !hasRole(to.meta.role)) return landing();
  return true;
});

export default router;
