<script setup>
import AppAlert from "../components/AppAlert.vue";
import { onMounted, ref } from "vue";
import { api, list, session } from "../api";
import UiIcon from "../components/UiIcon.vue";
import { gameImage } from "../gameImage";

const games = ref([]);
const venues = ref([]);
const tab = ref("games");
const editing = ref(false);
const id = ref(null);
const error = ref("");
const form = ref({});

async function load() {
  try {
    [games.value, venues.value] = await Promise.all([
      list("/games/"),
      list("/venues/"),
    ]);
  } catch (e) {
    error.value = e.message;
  }
}

function open(item = null) {
  id.value = item?.id || null;
  form.value = item
    ? { ...item }
    : tab.value === "games"
      ? {
          title: "",
          description: "",
          min_players: 2,
          max_players: 4,
          duration_minutes: 60,
          min_age: 0,
        }
      : { name: "", address: "", capacity: 20, description: "" };
  editing.value = true;
}

async function save() {
  try {
    await api(`/${tab.value}/${id.value ? `${id.value}/` : ""}`, {
      method: id.value ? "PATCH" : "POST",
      body: JSON.stringify(form.value),
    });
    editing.value = false;
    error.value = "";
    await load();
  } catch (e) {
    error.value = e.message;
  }
}

async function remove(item) {
  if (!confirm("Удалить запись?")) return;

  try {
    await api(`/${tab.value}/${item.id}/`, { method: "DELETE" });
    await load();
  } catch (e) {
    error.value = e.message;
  }
}

function playersLabel(game) {
  if (game.min_players !== game.max_players) {
    return `${game.min_players}–${game.max_players} игроков`;
  }
  const count = game.min_players;
  const lastTwo = count % 100;
  const last = count % 10;
  const word =
    lastTwo >= 11 && lastTwo <= 14
      ? "игроков"
      : last === 1
        ? "игрок"
        : last >= 2 && last <= 4
          ? "игрока"
          : "игроков";

  return `${count} ${word}`;
}

onMounted(load);
</script>

<template>
  <div class="page">
    <div class="eyebrow">НАШ КЛУБ / КАТАЛОГ</div>
    <h1>Игры и <em>места.</em></h1>
    <p class="lead">Всё, что нужно для хорошего игрового вечера.</p>
    <div class="section-bar">
      <div class="filters">
        <button
          :class="{ selected: tab === 'games' }"
          @click="
            tab = 'games';
            editing = false;
          "
        >
          Настольные игры</button
        ><button
          :class="{ selected: tab === 'venues' }"
          @click="
            tab = 'venues';
            editing = false;
          "
        >
          Площадки
        </button>
      </div>
      <v-btn
        v-if="session.user?.is_staff"
        class="primary-btn compact"
        @click="open()"
        ><UiIcon name="plus" /> Добавить</v-btn
      >
    </div>
    <AppAlert :message="error" />
    <form
      v-if="editing && session.user?.is_staff"
      class="form-panel"
      @submit.prevent="save"
    >
      <h3>
        {{ id ? "Изменить" : "Добавить" }}
        {{ tab === "games" ? "игру" : "площадку" }}
      </h3>
      <div class="form-grid">
        <template v-if="tab === 'games'"
          ><v-text-field
            v-model="form.title"
            label="Название"
            required /><v-text-field
            v-model.number="form.min_players"
            type="number"
            min="1"
            label="Минимум игроков"
            required /><v-text-field
            v-model.number="form.max_players"
            type="number"
            min="1"
            label="Максимум игроков"
            required /><v-text-field
            v-model.number="form.duration_minutes"
            type="number"
            min="1"
            label="Продолжительность, мин."
            required /><v-text-field
            v-model.number="form.min_age"
            type="number"
            min="0"
            label="Возраст" /></template
        ><template v-else
          ><v-text-field
            v-model="form.name"
            label="Название"
            required /><v-text-field
            v-model="form.address"
            label="Адрес"
            required /><v-text-field
            v-model.number="form.capacity"
            type="number"
            min="1"
            label="Вместимость"
            required /></template
        ><v-text-field v-model="form.description" label="Описание" />
      </div>
      <v-btn type="submit" class="primary-btn compact">Сохранить</v-btn>
    </form>
    <div class="catalog-list">
      <article
        v-for="(item, index) in tab === 'games' ? games : venues"
        :key="item.id"
        class="catalog-row"
      >
        <span class="catalog-index">{{
          String(index + 1).padStart(2, "0")
        }}</span>
        <div class="catalog-symbol">
          <img
            v-if="tab === 'games'"
            class="catalog-cover"
            :src="gameImage(item.title)"
            alt=""
          />
          <UiIcon v-else name="pin" />
        </div>
        <div class="catalog-info">
          <div class="eyebrow">
            {{ tab === "games" ? "НАСТОЛЬНАЯ ИГРА" : "ПЛОЩАДКА" }}
          </div>
          <h3>
            <router-link
              class="catalog-link"
              :to="{
                path: '/meetings',
                query: { [tab === 'games' ? 'game' : 'venue']: item.id },
              }"
              >{{ item.title || item.name }}</router-link
            >
          </h3>
          <router-link
            class="catalog-meetings-link"
            :to="{
              path: '/meetings',
              query: { [tab === 'games' ? 'game' : 'venue']: item.id },
            }"
            >Посмотреть встречи →</router-link
          >
          <p>{{ item.description || item.address }}</p>
        </div>
        <div class="catalog-meta">
          {{
            tab === "games"
              ? `${playersLabel(item)} · ${item.duration_minutes} мин`
              : `${item.capacity} мест`
          }}
        </div>
        <div v-if="session.user?.is_staff" class="mini-actions">
          <button @click="open(item)">Изменить</button
          ><button @click="remove(item)">Удалить</button>
        </div>
      </article>
    </div>
  </div>
</template>
