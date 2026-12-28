<script setup>
import AppAlert from "../components/AppAlert.vue";
import { onMounted, ref } from "vue";
import { api, loadSession, session } from "../api";

const error = ref("");
const message = ref("");
const profile = ref({
  bio: "",
  experience_level: "beginner",
  preferred_contact: "",
});
const username = ref({ new_username: "", current_password: "" });
const password = ref({ new_password: "", current_password: "" });

onMounted(() => {
  if (session.player) profile.value = { ...profile.value, ...session.player };
});

async function saveProfile() {
  error.value = "";
  message.value = "";

  try {
    const path = session.player
      ? `/players/${session.player.id}/`
      : "/players/";

    await api(path, {
      method: session.player ? "PATCH" : "POST",
      body: JSON.stringify({
        bio: profile.value.bio,
        experience_level: profile.value.experience_level,
        preferred_contact: profile.value.preferred_contact,
      }),
    });
    await loadSession();
    error.value = "";
    message.value = "Профиль сохранён.";
  } catch (e) {
    error.value = e.message;
  }
}

async function change(kind, data) {
  error.value = "";
  message.value = "";

  try {
    await api(`/auth/users/set_${kind}/`, {
      method: "POST",
      body: JSON.stringify(data),
    });
    await loadSession();
    error.value = "";
    message.value = "Данные обновлены.";
    if (kind === "username")
      username.value = { new_username: "", current_password: "" };
    if (kind === "password")
      password.value = { new_password: "", current_password: "" };
  } catch (e) {
    error.value = e.message;
  }
}
</script>

<template>
  <div class="page narrow">
    <div class="eyebrow">МОЁ ПРОСТРАНСТВО</div>
    <h1>Личный <em>кабинет.</em></h1>
    <p class="lead">Ваш профиль и настройки учётной записи.</p>
    <AppAlert :message="error" />
    <AppAlert :message="message" type="success" />
    <section class="form-panel">
      <div class="eyebrow">01 / ИГРОК</div>
      <h2>Профиль</h2>
      <form @submit.prevent="saveProfile">
        <v-text-field v-model="profile.bio" label="О себе" /><v-select
          v-model="profile.experience_level"
          :items="[
            { title: 'Новичок', value: 'beginner' },
            { title: 'Любитель', value: 'amateur' },
            { title: 'Опытный', value: 'experienced' },
          ]"
          label="Опыт"
        /><v-text-field
          v-model="profile.preferred_contact"
          label="Контакт для связи"
        /><v-btn type="submit" class="primary-btn compact">{{
          session.player ? "Сохранить профиль" : "Создать профиль"
        }}</v-btn>
      </form>
    </section>
    <div class="two-col">
      <section class="form-panel">
        <div class="eyebrow">02 / АККАУНТ</div>
        <h2>Имя пользователя</h2>
        <form @submit.prevent="change('username', username)">
          <v-text-field
            v-model="username.new_username"
            label="Новое имя"
            required
          /><v-text-field
            v-model="username.current_password"
            label="Текущий пароль"
            type="password"
            required
          /><v-btn type="submit" class="outline-btn">Изменить имя</v-btn>
        </form>
      </section>
      <section class="form-panel">
        <div class="eyebrow">03 / БЕЗОПАСНОСТЬ</div>
        <h2>Пароль</h2>
        <form @submit.prevent="change('password', password)">
          <v-text-field
            v-model="password.current_password"
            label="Текущий пароль"
            type="password"
            required
          /><v-text-field
            v-model="password.new_password"
            label="Новый пароль"
            type="password"
            required
          /><v-btn type="submit" class="outline-btn">Изменить пароль</v-btn>
        </form>
      </section>
    </div>
  </div>
</template>
