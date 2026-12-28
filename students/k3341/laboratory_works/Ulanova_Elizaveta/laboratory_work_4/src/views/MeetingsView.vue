<script setup>
import AppAlert from "../components/AppAlert.vue";
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api, list, session } from "../api";
import MeetingCard from "../components/MeetingCard.vue";
import UiIcon from "../components/UiIcon.vue";
import { displayMeetingStatus } from "../meetingStatus";

const route = useRoute();
const router = useRouter();
const meetings = ref([]);
const games = ref([]);
const venues = ref([]);
const filter = ref("all");
const error = ref("");
const message = ref("");
const showForm = ref(false);
const form = ref({
  title: "",
  game: null,
  venue: null,
  starts_at: "",
  capacity: null,
  description: "",
});
const capacityOptions = computed(() => {
  const game = games.value.find((item) => item.id === form.value.game);

  if (!game) return [];

  return Array.from(
    { length: game.max_players - game.min_players + 1 },
    (_, index) => game.min_players + index,
  );
});

watch(
  () => form.value.game,
  () => {
    form.value.capacity = capacityOptions.value[0] ?? null;
  },
);
const selectedGame = computed(() =>
  typeof route.query.game === "string" ? route.query.game : "",
);
const selectedVenue = computed(() =>
  typeof route.query.venue === "string" ? route.query.venue : "",
);
const visibleMeetings = computed(() =>
  meetings.value.filter(
    (meeting) =>
      (filter.value === "requests"
        ? meeting.approval_status !== "approved"
        : meeting.approval_status === "approved" &&
          (filter.value === "all" ||
            displayMeetingStatus(meeting) === filter.value)) &&
      (!selectedGame.value || String(meeting.game) === selectedGame.value) &&
      (!selectedVenue.value || String(meeting.venue) === selectedVenue.value),
  ),
);

function setCatalogFilter(key, value) {
  const query = { ...route.query };

  if (value) query[key] = value;
  else delete query[key];
  router.replace({ query });
}

function resetFilters() {
  filter.value = "all";
  const query = { ...route.query };

  delete query.game;
  delete query.venue;
  router.replace({ query });
}

async function loadMeetings() {
  try {
    [meetings.value, games.value, venues.value] = await Promise.all([
      list("/meetings/"),
      list("/games/"),
      list("/venues/"),
    ]);
  } catch (e) {
    error.value = e.message;
  }
}

function minimumStartTime() {
  const nextMinute = new Date(Math.ceil((Date.now() + 1) / 60000) * 60000);
  const localTime = new Date(
    nextMinute.getTime() - nextMinute.getTimezoneOffset() * 60000,
  );

  return localTime.toISOString().slice(0, 16);
}

async function createMeeting() {
  if (
    !form.value.starts_at ||
    new Date(form.value.starts_at).getTime() <= Date.now()
  ) {
    error.value = "Выберите дату и время встречи в будущем.";

    return;
  }
  error.value = "";
  message.value = "";
  try {
    await api("/meetings/", {
      method: "POST",
      body: JSON.stringify({
        ...form.value,
        starts_at: new Date(form.value.starts_at).toISOString(),
      }),
    });
    showForm.value = false;
    filter.value = "requests";
    await router.replace({ path: "/meetings" });
    message.value =
      "Заявка отправлена администратору. После подтверждения встреча появится на афише.";
    form.value = {
      title: "",
      game: null,
      venue: null,
      starts_at: "",
      capacity: null,
      description: "",
    };
    await loadMeetings();
  } catch (e) {
    error.value = e.message;
  }
}

function catalogName(items, id) {
  return (
    items.find((item) => item.id === id)?.title ||
    items.find((item) => item.id === id)?.name ||
    "—"
  );
}
onMounted(loadMeetings);
</script>

<template>
  <div class="page">
    <div class="intro-row">
      <div>
        <div class="eyebrow">КЛУБ «СВОЙ ХОД» / АФИША</div>
        <h1>Встречаемся<br /><em>за игрой.</em></h1>
        <p class="lead">
          Выбирайте вечер, находите компанию и садитесь за стол.
        </p>
      </div>
      <img class="intro-banner" src="../assets/banner.png" alt="" />
    </div>
    <div class="section-bar">
      <div>
        <div class="eyebrow">ВЫБИРАЙТЕ СВОЮ ИГРУ</div>
        <h2>
          Ближайшие встречи
          <span class="count">{{
            visibleMeetings.length.toString().padStart(2, "0")
          }}</span>
        </h2>
      </div>
      <v-btn class="primary-btn compact" @click="showForm = !showForm"
        ><UiIcon name="plus" /> Создать встречу</v-btn
      >
    </div>
    <div class="filters">
      <button
        v-for="item in [
          { id: 'all', title: 'Все встречи' },
          { id: 'planned', title: 'Запланированы' },
          { id: 'active', title: 'Идут сейчас' },
          { id: 'completed', title: 'Завершены' },
          {
            id: 'requests',
            title: session.user?.is_staff ? 'Заявки' : 'Мои заявки',
          },
        ]"
        :key="item.id"
        :class="{ selected: filter === item.id }"
        @click="filter = item.id"
      >
        {{ item.title }}
      </button>
    </div>
    <div class="meeting-catalog-filters" aria-label="Фильтры встреч">
      <label>
        <span>Игра</span>
        <select
          :value="selectedGame"
          @change="setCatalogFilter('game', $event.target.value)"
        >
          <option value="">Все игры</option>
          <option v-for="game in games" :key="game.id" :value="String(game.id)">
            {{ game.title }}
          </option>
        </select>
      </label>
      <label>
        <span>Площадка</span>
        <select
          :value="selectedVenue"
          @change="setCatalogFilter('venue', $event.target.value)"
        >
          <option value="">Все площадки</option>
          <option
            v-for="venue in venues"
            :key="venue.id"
            :value="String(venue.id)"
          >
            {{ venue.name }}
          </option>
        </select>
      </label>
      <button
        v-if="selectedGame || selectedVenue || filter !== 'all'"
        class="reset-meeting-filters"
        @click="resetFilters"
      >
        Сбросить фильтры
      </button>
    </div>
    <AppAlert :message="error" />
    <AppAlert :message="message" type="success" />
    <form v-if="showForm" class="form-panel" @submit.prevent="createMeeting">
      <h3>Заявка на встречу</h3>
      <p class="muted">
        Администратор проверит площадку и подтвердит возможность проведения.
      </p>
      <p v-if="!session.player" class="muted">
        Сначала создайте профиль в разделе «Аккаунт».
      </p>
      <div class="form-grid">
        <v-text-field v-model="form.title" label="Название" required /><v-select
          v-model="form.game"
          :items="games"
          item-title="title"
          item-value="id"
          label="Игра"
          required
        /><v-select
          v-model="form.venue"
          :items="venues"
          item-title="name"
          item-value="id"
          label="Площадка"
          required
        /><v-text-field
          v-model="form.starts_at"
          label="Дата и время"
          type="datetime-local"
          :min="minimumStartTime()"
          required
        /><v-select
          v-model="form.capacity"
          :items="capacityOptions"
          :disabled="!form.game"
          label="Количество мест"
          required
        /><v-text-field v-model="form.description" label="Описание" />
      </div>
      <v-btn type="submit" class="primary-btn compact">Отправить заявку</v-btn>
    </form>
    <div v-if="visibleMeetings.length" class="meeting-grid">
      <MeetingCard
        v-for="(meeting, index) in visibleMeetings"
        :key="meeting.id"
        :meeting="meeting"
        :index="index"
        :game-title="catalogName(games, meeting.game)"
        :venue-name="catalogName(venues, meeting.venue)"
      />
    </div>
    <div v-else class="empty">
      {{
        selectedGame || selectedVenue || filter !== "all"
          ? "По выбранным фильтрам встреч не найдено."
          : "Пока здесь нет встреч."
      }}
    </div>
  </div>
</template>
