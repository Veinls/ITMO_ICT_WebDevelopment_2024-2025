<script setup>
import AppAlert from "../components/AppAlert.vue";
import { computed, onMounted, ref } from "vue";
import { api, session } from "../api";

const data = ref({});
const error = ref("");
const sections = [
  {
    key: "popular-games",
    title: "Популярные игры",
    note: "Количество записей на встречи",
    name: "title",
    value: "registrations",
    unit: "записей",
  },
  {
    adminOnly: true,
    key: "meeting-occupancy",
    title: "Заполненность встреч",
    note: "Доля занятых мест",
    name: "title",
    value: "occupancy_percent",
    unit: "%",
  },
  {
    adminOnly: true,
    key: "player-attendance",
    title: "Посещаемость",
    note: "Доля посещённых встреч",
    name: "user__username",
    value: "attendance_percent",
    unit: "%",
  },
  {
    key: "leaderboard",
    title: "Рейтинг игроков",
    note: "Победы в завершённых партиях",
    name: "user__username",
    value: "wins",
    unit: "побед",
  },
];

const visibleSections = computed(() =>
  sections.filter((section) => !section.adminOnly || session.user?.is_staff),
);

onMounted(async () => {
  try {
    const values = await Promise.all(
      visibleSections.value.map((section) => api(`/analytics/${section.key}/`)),
    );

    visibleSections.value.forEach((section, index) => {
      data.value[section.key] = values[index];
    });
  } catch (e) {
    error.value = e.message;
  }
});

function unitLabel(section, number) {
  if (number == null) return "";
  if (section.unit === "%") return "%";
  const n = Math.abs(number) % 100;
  const last = n % 10;
  const form =
    n >= 11 && n <= 14 ? 2 : last === 1 ? 0 : last >= 2 && last <= 4 ? 1 : 2;

  return (
    section.key === "leaderboard"
      ? ["победа", "победы", "побед"]
      : ["запись", "записи", "записей"]
  )[form];
}

function value(number) {
  return number == null ? "—" : Math.round(number * 10) / 10;
}
</script>

<template>
  <div class="page">
    <div class="eyebrow">КЛУБ В ЦИФРАХ</div>
    <h1>Немного <em>статистики.</em></h1>
    <p class="lead">Игры, встречи и достижения нашего клуба.</p>
    <AppAlert :message="error" />
    <div class="analytics-grid">
      <section
        v-for="(section, index) in visibleSections"
        :key="section.key"
        class="analytics-card"
      >
        <div class="analytics-head">
          <div>
            <div class="eyebrow">0{{ index + 1 }} / АНАЛИТИКА</div>
            <h2>{{ section.title }}</h2>
            <p>{{ section.note }}</p>
          </div>
        </div>
        <div v-for="row in data[section.key]" :key="row.id" class="stat-row">
          <span>{{ row[section.name] }}</span><strong
            >{{ value(row[section.value]) }}
            <small>{{ unitLabel(section, row[section.value]) }}</small></strong
          >
        </div>
        <p v-if="data[section.key]?.length === 0" class="muted">
          Пока нет данных.
        </p>
      </section>
    </div>
  </div>
</template>
