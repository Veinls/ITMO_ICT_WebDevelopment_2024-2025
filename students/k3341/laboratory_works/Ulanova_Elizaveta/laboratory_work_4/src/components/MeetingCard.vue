<script setup>
import UiIcon from "./UiIcon.vue";
import { gameImage } from "../gameImage";
import { displayMeetingStatus } from "../meetingStatus";

defineProps({
  meeting: { type: Object, required: true },
  index: { type: Number, required: true },
  gameTitle: { type: String, required: true },
  venueName: { type: String, required: true },
});

const statusLabels = {
  planned: "Скоро",
  active: "Идёт игра",
  completed: "Завершена",
  cancelled: "Отменена",
};

function formatDate(value) {
  return new Date(value).toLocaleString("ru-RU", {
    day: "numeric",
    month: "long",
    hour: "2-digit",
    minute: "2-digit",
  });
}
</script>

<template>
  <router-link :to="`/meetings/${meeting.id}`" class="meeting-card">
    <div class="card-top">
      <span class="status-pill"
        ><span class="status-dot"></span
        >{{
          meeting.approval_status === "pending"
            ? "На рассмотрении"
            : meeting.approval_status === "rejected"
              ? "Отклонена"
              : statusLabels[displayMeetingStatus(meeting)]
        }}</span
      >
      <span class="card-num">{{ String(index + 1).padStart(2, "0") }} /</span>
    </div>
    <div class="card-icon">
      <img class="meeting-cover" :src="gameImage(gameTitle)" alt="" />
    </div>
    <div class="card-body">
      <div class="eyebrow">{{ gameTitle }}</div>
      <h3>{{ meeting.title }}</h3>
      <p>
        {{ meeting.description || "Встречаемся за любимой настольной игрой." }}
      </p>
      <div class="card-meta">
        <span><UiIcon name="clock" /> {{ formatDate(meeting.starts_at) }}</span>
        <span><UiIcon name="pin" /> {{ venueName }}</span>
      </div>
      <div class="card-footer">
        <span>До {{ meeting.capacity }} игроков</span>
        <UiIcon name="arrow-up-right" class="arrow" />
      </div>
    </div>
  </router-link>
</template>
