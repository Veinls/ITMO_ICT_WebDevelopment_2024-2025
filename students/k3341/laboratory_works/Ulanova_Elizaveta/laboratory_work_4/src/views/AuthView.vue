<script setup>
import AppAlert from "../components/AppAlert.vue";
import { ref } from "vue";
import { useRouter } from "vue-router";
import { api, loadSession, setToken } from "../api";
import UiIcon from "../components/UiIcon.vue";

const router = useRouter();
const register = ref(false);
const username = ref("");
const password = ref("");
const repeat = ref("");
const error = ref("");
const busy = ref(false);

async function submit() {
  error.value = "";
  busy.value = true;

  try {
    if (register.value) {
      await api("/auth/users/", {
        method: "POST",
        body: JSON.stringify({
          username: username.value,
          password: password.value,
          re_password: repeat.value,
        }),
      });
    }

    const result = await api("/auth/token/login/", {
      method: "POST",
      body: JSON.stringify({
        username: username.value,
        password: password.value,
      }),
    });

    setToken(result.auth_token);
    await loadSession();
    router.push("/meetings");
  } catch (e) {
    error.value = e.message;
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <div class="auth-layout">
    <section class="auth-story">
      <div>
        <div class="eyebrow light">КЛУБ НАСТОЛЬНЫХ ИГР</div>
        <h1>Собираемся<br />играть<span class="lime">.</span></h1>
        <p>Новые игры, знакомые лица и вечера, которые хочется повторить.</p>
      </div>
      <img class="auth-illustration" src="../assets/banner.png" alt="" />
      <div class="story-bottom">ВАШЕ МЕСТО ЗА СТОЛОМ <span>01 — 04</span></div>
    </section>
    <section class="auth-form">
      <div class="auth-inner">
        <div class="eyebrow">РАДЫ ВАС ВИДЕТЬ</div>
        <h2>{{ register ? "Создать аккаунт" : "С возвращением" }}</h2>
        <p class="muted">
          {{
            register
              ? "Присоединяйтесь к нашему клубу."
              : "Войдите, чтобы выбрать свою следующую игру."
          }}
        </p>
        <form @submit.prevent="submit">
          <v-text-field
            v-model="username"
            label="Имя пользователя"
            required
          /><v-text-field
            v-model="password"
            label="Пароль"
            type="password"
            required
          /><v-text-field
            v-if="register"
            v-model="repeat"
            label="Повторите пароль"
            type="password"
            required
          />
          <AppAlert :message="error" />
          <v-btn type="submit" class="primary-btn" :loading="busy" block
            >{{ register ? "Зарегистрироваться" : "Войти в клуб" }}
            <UiIcon name="arrow-up-right"
          /></v-btn>
        </form>
        <p class="auth-switch">
          {{ register ? "Уже есть аккаунт?" : "Ещё нет аккаунта?" }}
          <button
            @click="
              register = !register;
              error = '';
            "
          >
            {{ register ? "Войти" : "Зарегистрироваться" }}
          </button>
        </p>
      </div>
    </section>
  </div>
</template>
