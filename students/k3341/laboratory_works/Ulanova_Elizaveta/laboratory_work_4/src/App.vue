<script setup>
import { useRouter } from "vue-router";
import UiIcon from "./components/UiIcon.vue";
import { api, clearSession, session } from "./api";

const router = useRouter();

async function logout() {
  try {
    await api("/auth/token/logout/", { method: "POST" });
  } finally {
    clearSession();
    router.push("/login");
  }
}
</script>

<template>
  <v-app>
    <header class="topbar">
      <router-link to="/meetings" class="brand" aria-label="Свой ход — встречи">
        <img src="./assets/logo-horizontal.png" alt="Свой ход" />
      </router-link>
      <nav v-if="session.token" aria-label="Главная навигация">
        <router-link to="/meetings">Встречи</router-link>
        <router-link to="/catalog">Игры и места</router-link>
        <router-link to="/analytics">Статистика</router-link>
      </nav>
      <div v-if="session.token" class="top-actions">
        <router-link to="/account" class="account-link">{{
          session.user?.username
        }}</router-link>
        <button class="logout" @click="logout">
          Выйти <UiIcon name="arrow-up-right" />
        </button>
      </div>
      <span v-else class="top-caption"
        >Клуб настольных игр · Санкт-Петербург</span
      >
    </header>
    <v-main><router-view /></v-main>
    <footer>
      <span>Свой ход</span><span>Хорошая игра начинается с компании.</span
      ><span>Клуб настольных игр © 2026</span>
    </footer>
  </v-app>
</template>
