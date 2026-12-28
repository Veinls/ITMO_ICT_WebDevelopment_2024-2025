import { createApp } from "vue";
import { createRouter, createWebHistory } from "vue-router";
import { createVuetify } from "vuetify";
import { aliases, mdi } from "vuetify/iconsets/mdi-svg";
import {
  VAlert,
  VApp,
  VBtn,
  VMain,
  VSelect,
  VTextField,
} from "vuetify/components";
import "vuetify/styles";
import "./style.css";
import App from "./App.vue";
import AuthView from "./views/AuthView.vue";
import MeetingsView from "./views/MeetingsView.vue";
import MeetingView from "./views/MeetingView.vue";
import AccountView from "./views/AccountView.vue";
import CatalogView from "./views/CatalogView.vue";
import AnalyticsView from "./views/AnalyticsView.vue";
import { loadSession, session } from "./api";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", redirect: "/meetings" },
    { path: "/login", component: AuthView },
    { path: "/meetings", component: MeetingsView },
    { path: "/meetings/:id", component: MeetingView },
    { path: "/account", component: AccountView },
    { path: "/catalog", component: CatalogView },
    { path: "/analytics", component: AnalyticsView },
  ],
});

router.beforeEach((to) => {
  if (!session.token && to.path !== "/login") return "/login";
  if (session.token && to.path === "/login") return "/meetings";
});

if (session.token) await loadSession().catch(() => {});

createApp(App)
  .use(router)
  .use(
    createVuetify({
      components: { VAlert, VApp, VBtn, VMain, VSelect, VTextField },
      icons: { defaultSet: "mdi", aliases, sets: { mdi } },
      defaults: {
        VTextField: { variant: "outlined", color: "primary" },
        VSelect: { variant: "outlined", color: "primary" },
        VBtn: { elevation: 0 },
      },
      theme: {
        themes: {
          light: {
            colors: {
              primary: "#315c42",
              error: "#a13d35",
              success: "#386b42",
            },
          },
        },
      },
    }),
  )
  .mount("#app");
