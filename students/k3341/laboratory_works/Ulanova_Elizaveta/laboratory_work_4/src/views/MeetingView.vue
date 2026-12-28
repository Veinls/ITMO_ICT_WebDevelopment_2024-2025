<script setup>
import AppAlert from "../components/AppAlert.vue";
import { gameImage } from "../gameImage";
import { displayMeetingStatus } from "../meetingStatus";
import { computed, onMounted, onUnmounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api, session } from "../api";
import UiIcon from "../components/UiIcon.vue";

const route = useRoute();
const router = useRouter();
const meeting = ref(null);
const error = ref("");
const edit = ref(false);
const draft = ref({});
const roundNumber = ref(1);
const resultId = ref(null);
const result = ref({
  round: null,
  participation: null,
  place: 1,
  points: 0,
  status: "finished",
});
const myParticipation = computed(() =>
  meeting.value?.participations.find((p) => p.player.id === session.player?.id),
);
const canManageMeeting = computed(
  () =>
    meeting.value?.organizer.id === session.player?.id ||
    session.user?.is_staff,
);
const currentTime = ref(Date.now());
let clockTimer;
const startBlockReason = computed(() => {
  if (!meeting.value) return "";
  if (["completed", "cancelled"].includes(meeting.value.status))
    return "Встреча завершена или отменена.";
  if (currentTime.value < new Date(meeting.value.starts_at).getTime())
    return "Партия может начаться не раньше времени встречи.";
  const count = meeting.value.participations.filter((entry) =>
    ["registered", "attended"].includes(entry.status),
  ).length;

  if (count < meeting.value.game.min_players)
    return `Для начала партии нужно минимум ${meeting.value.game.min_players} записанных участников. Сейчас: ${count}.`;

  return "";
});
const registeredCount = computed(
  () =>
    (meeting.value?.participations || []).filter((entry) =>
      ["registered", "attended"].includes(entry.status),
    ).length,
);
const hasMinimumParticipants = computed(
  () =>
    meeting.value && registeredCount.value >= meeting.value.game.min_players,
);
const editableRounds = computed(() =>
  (meeting.value?.rounds || []).filter((round) =>
    ["planned", "active"].includes(round.status),
  ),
);
const eligibleParticipants = computed(() => {
  const round = meeting.value?.rounds.find(
    (item) => item.id === result.value.round,
  );

  return (meeting.value?.participations || []).filter(
    (entry) =>
      !["cancelled", "absent"].includes(entry.status) &&
      (!round ||
        !round.results.some(
          (item) =>
            item.participation === entry.id && item.id !== resultId.value,
        )),
  );
});

function canCompleteRound(round) {
  return (
    round.results.length >= meeting.value.game.min_players &&
    round.results.length <= meeting.value.game.max_players &&
    round.results.every(
      (item) => item.status !== "finished" || item.place != null,
    )
  );
}

const participationLabels = {
  registered: "Записан",
  attended: "Посетил",
  absent: "Не пришёл",
  cancelled: "Отменил запись",
};
const statusLabel = {
  planned: "Запланирована",
  active: "Идёт",
  completed: "Завершена",
  cancelled: "Отменена",
};

async function loadMeeting() {
  try {
    meeting.value = await api(`/meetings/${route.params.id}/`);
    draft.value = {
      title: meeting.value.title,
      description: meeting.value.description,
      capacity: meeting.value.capacity,
      status: meeting.value.status,
    };
    const usedNumbers = new Set(
      meeting.value.rounds.map((round) => round.number),
    );
    let nextNumber = 1;

    while (usedNumbers.has(nextNumber)) nextNumber++;
    roundNumber.value = nextNumber;
    error.value = "";
  } catch (e) {
    error.value = e.message;
  }
}

async function changeResource(path, method, data) {
  try {
    await api(path, {
      method,
      ...(data ? { body: JSON.stringify(data) } : {}),
    });
    edit.value = false;
    await loadMeeting();

    return true;
  } catch (e) {
    error.value = e.message;

    return false;
  }
}

async function removeMeeting() {
  if (!confirm("Удалить встречу?")) return;

  try {
    await api(`/meetings/${route.params.id}/`, { method: "DELETE" });
    router.push("/meetings");
  } catch (e) {
    error.value = e.message;
  }
}

async function addRound() {
  if (
    meeting.value.rounds.some((round) => round.number === roundNumber.value)
  ) {
    error.value = "Партия с таким номером уже существует.";

    return;
  }
  await changeResource("/rounds/", "POST", {
    meeting: meeting.value.id,
    number: roundNumber.value,
  });
}

async function removeRound(round) {
  if (!confirm(`Удалить партию № ${round.number} и все её результаты?`)) return;
  if (result.value.round === round.id) resetResult();
  await changeResource(`/rounds/${round.id}/`, "DELETE");
}

function date(value) {
  return new Date(value).toLocaleString("ru-RU", {
    dateStyle: "long",
    timeStyle: "short",
  });
}

function editResult(item) {
  resultId.value = item.id;
  result.value = {
    round: item.round,
    participation: item.participation,
    place: item.place,
    points: item.points,
    status: item.status,
  };
}

async function saveResult() {
  const path = resultId.value ? `/results/${resultId.value}/` : "/results/";
  const method = resultId.value ? "PATCH" : "POST";

  if (await changeResource(path, method, result.value)) resetResult();
}

function resetResult() {
  resultId.value = null;
  error.value = "";
  result.value = {
    round: null,
    participation: null,
    place: 1,
    points: 0,
    status: "finished",
  };
}
onMounted(() => {
  loadMeeting();
  clockTimer = setInterval(() => {
    currentTime.value = Date.now();
  }, 30000);
});
onUnmounted(() => clearInterval(clockTimer));
</script>

<template>
  <div class="page narrow">
    <router-link to="/meetings" class="back-link"
      ><UiIcon name="arrow-left" /> Все встречи</router-link
    >
    <AppAlert :message="error" />
    <template v-if="meeting"
      ><div class="detail-heading">
        <div>
          <div class="eyebrow">
            {{ meeting.game.title }} /
            {{
              meeting.approval_status === "pending"
                ? "На рассмотрении"
                : meeting.approval_status === "rejected"
                  ? "Отклонена"
                  : statusLabel[displayMeetingStatus(meeting, currentTime)]
            }}
          </div>
          <h1>{{ meeting.title }}<em>.</em></h1>
          <p class="lead">
            {{
              meeting.description || "Встречаемся за любимой настольной игрой."
            }}
          </p>
        </div>
        <div class="detail-icon">
          <img
            class="detail-cover"
            :src="gameImage(meeting.game.title)"
            alt=""
          />
        </div>
      </div>
      <div class="detail-meta">
        <div>
          <span>КОГДА</span><strong>{{ date(meeting.starts_at) }}</strong>
        </div>
        <div>
          <span>ГДЕ</span><strong>{{ meeting.venue.name }}</strong
          ><small>{{ meeting.venue.address }}</small>
        </div>
        <div>
          <span>МЕСТА</span><strong>До {{ meeting.capacity }} игроков</strong>
        </div>
      </div>
      <p v-if="meeting.approval_status === 'pending'" class="form-panel muted">
        Заявка ожидает подтверждения администратора. Запись на встречу откроется
        после подтверждения.
      </p>
      <p v-if="meeting.approval_status === 'rejected'" class="form-panel muted">
        Администратор отклонил заявку. При необходимости создайте новую.
      </p>
      <p
        v-if="
          session.user?.is_staff &&
          meeting.approval_status === 'pending' &&
          currentTime >= new Date(meeting.starts_at).getTime()
        "
        class="muted"
      >
        Время заявки прошло. Подтвердить её нельзя; организатор может создать
        новую заявку.
      </p>
      <div
        v-if="session.user?.is_staff && meeting.approval_status === 'pending'"
        class="action-line"
      >
        <v-btn
          class="primary-btn compact"
          :disabled="currentTime >= new Date(meeting.starts_at).getTime()"
          @click="
            changeResource(`/meetings/${meeting.id}/`, 'PATCH', {
              approval_status: 'approved',
            })
          "
          >Подтвердить заявку</v-btn
        >
        <v-btn
          class="outline-btn"
          @click="
            changeResource(`/meetings/${meeting.id}/`, 'PATCH', {
              approval_status: 'rejected',
            })
          "
          >Отклонить заявку</v-btn
        >
      </div>
      <p
        v-if="
          meeting.approval_status === 'approved' &&
          meeting.status === 'planned' &&
          currentTime >= new Date(meeting.starts_at).getTime()
        "
        class="form-panel muted"
      >
        Время встречи прошло, запись закрыта.
      </p>
      <div class="action-line">
        <v-btn
          v-if="
            !myParticipation &&
            session.player &&
            meeting.status === 'planned' &&
            meeting.approval_status === 'approved' &&
            currentTime < new Date(meeting.starts_at).getTime()
          "
          class="primary-btn compact"
          @click="
            changeResource('/participations/', 'POST', { meeting: meeting.id })
          "
          >Записаться <UiIcon name="arrow-up-right" /></v-btn
        ><v-btn
          v-if="
            myParticipation &&
            myParticipation.status === 'cancelled' &&
            meeting.approval_status === 'approved' &&
            meeting.status === 'planned' &&
            currentTime < new Date(meeting.starts_at).getTime()
          "
          class="primary-btn compact"
          @click="
            changeResource(`/participations/${myParticipation.id}/`, 'PATCH', {
              status: 'registered',
            })
          "
          >Записаться снова</v-btn
        ><v-btn
          v-if="
            myParticipation &&
            myParticipation.status === 'registered' &&
            meeting.status === 'planned'
          "
          class="outline-btn"
          @click="
            changeResource(`/participations/${myParticipation.id}/`, 'PATCH', {
              status: 'cancelled',
            })
          "
          >Отменить запись</v-btn
        ><router-link v-if="!session.player" to="/account"
          >Создайте профиль, чтобы записаться</router-link
        ><template v-if="canManageMeeting"
          ><v-btn
            v-if="meeting.approval_status !== 'rejected'"
            class="outline-btn"
            @click="edit = !edit"
            >Изменить встречу</v-btn
          ><v-btn class="outline-btn" @click="removeMeeting"
            >Удалить</v-btn
          ></template
        >
      </div>
      <form
        v-if="edit"
        class="form-panel"
        @submit.prevent="
          changeResource(`/meetings/${meeting.id}/`, 'PATCH', draft)
        "
      >
        <h3>Редактирование встречи</h3>
        <div class="form-grid">
          <v-text-field v-model="draft.title" label="Название" /><v-text-field
            v-model="draft.description"
            label="Описание"
          /><v-select
            v-model="draft.capacity"
            :items="
              Array.from(
                {
                  length:
                    meeting.game.max_players - meeting.game.min_players + 1,
                },
                (_, index) => meeting.game.min_players + index,
              )
            "
            :disabled="meeting.approval_status === 'approved'"
            label="Количество мест"
          /><v-select
            v-model="draft.status"
            :disabled="meeting.approval_status !== 'approved'"
            :items="
              Object.entries(statusLabel).map(([value, title]) => ({
                value,
                title,
              }))
            "
            label="Статус"
          />
        </div>
        <p v-if="meeting.approval_status === 'approved'" class="muted">
          Для изменения площадки, игры, времени или вместимости создайте новую
          заявку.
        </p>
        <v-btn type="submit" class="primary-btn compact">Сохранить</v-btn>
      </form>
      <div class="detail-columns">
        <section>
          <div class="section-bar">
            <div>
              <div class="eyebrow">КОМПАНИЯ ЗА СТОЛОМ</div>
              <h2>
                Участники
                <span class="count">{{ meeting.participations.length }}</span>
              </h2>
            </div>
          </div>
          <div
            v-for="entry in meeting.participations"
            :key="entry.id"
            class="list-row"
          >
            <div>
              <strong>{{ entry.player.username }}</strong>
              <p>{{ participationLabels[entry.status] || entry.status }}</p>
            </div>
            <select
              v-if="canManageMeeting"
              :value="entry.status"
              aria-label="Статус участника"
              @change="
                changeResource(`/participations/${entry.id}/`, 'PATCH', {
                  status: $event.target.value,
                })
              "
            >
              <option value="registered">Записан</option>
              <option value="attended">Посетил</option>
              <option value="absent">Не пришёл</option>
              <option value="cancelled">Отменил</option>
            </select>
          </div>
          <p v-if="!meeting.participations.length" class="muted">
            Пока никто не записался.
          </p>
        </section>
        <section>
          <div class="section-bar">
            <div>
              <div class="eyebrow">ИГРОВАЯ ИСТОРИЯ</div>
              <h2>
                Партии <span class="count">{{ meeting.rounds.length }}</span>
              </h2>
            </div>
          </div>
          <div
            v-for="round in meeting.rounds"
            :key="round.id"
            class="round-card"
          >
            <strong>Партия № {{ round.number }}</strong
            ><span class="muted"> · {{ statusLabel[round.status] }}</span>
            <div
              v-for="item in round.results"
              :key="item.id"
              class="result-line"
            >
              <span
                >Место {{ item.place || "—" }} ·
                {{
                  meeting.participations.find(
                    (p) => p.id === item.participation,
                  )?.player.username || "Участник"
                }}</span
              ><span>{{ item.points ?? "—" }} очков</span
              ><button
                v-if="
                  canManageMeeting &&
                  ['planned', 'active'].includes(round.status)
                "
                @click="editResult(item)"
              >
                Изменить</button
              ><button
                v-if="
                  canManageMeeting &&
                  ['planned', 'active'].includes(round.status)
                "
                @click="changeResource(`/results/${item.id}/`, 'DELETE')"
              >
                Удалить
              </button>
            </div>
            <div v-if="canManageMeeting" class="mini-actions">
              <button
                v-if="round.status === 'planned'"
                :disabled="Boolean(startBlockReason)"
                @click="
                  changeResource(`/rounds/${round.id}/`, 'PATCH', {
                    status: 'active',
                    started_at: new Date().toISOString(),
                  })
                "
              >
                Начать</button
              ><button
                v-if="round.status === 'active'"
                :disabled="!canCompleteRound(round)"
                @click="
                  changeResource(`/rounds/${round.id}/`, 'PATCH', {
                    status: 'completed',
                    finished_at: new Date().toISOString(),
                  })
                "
              >
                Завершить</button
              ><button
                v-if="
                  round.status === 'completed' || round.status === 'cancelled'
                "
                @click="
                  changeResource(`/rounds/${round.id}/`, 'PATCH', {
                    status: 'planned',
                    started_at: null,
                    finished_at: null,
                  })
                "
              >
                Открыть для исправлений</button
              ><button @click="removeRound(round)">Удалить партию</button>
            </div>
            <p
              v-if="
                canManageMeeting &&
                round.status === 'planned' &&
                startBlockReason
              "
              class="muted"
            >
              {{ startBlockReason }}
            </p>
            <p
              v-if="
                canManageMeeting &&
                round.status === 'active' &&
                !canCompleteRound(round)
              "
              class="muted"
            >
              Для завершения добавьте результаты: от
              {{ meeting.game.min_players }} до
              {{ meeting.game.max_players }} игроков. Для завершивших партию
              укажите места.
            </p>
          </div>
          <p v-if="!meeting.rounds.length" class="muted">Партий пока нет.</p>
          <form
            v-if="
              canManageMeeting &&
              meeting.approval_status === 'approved' &&
              !['completed', 'cancelled'].includes(meeting.status)
            "
            class="mini-form"
            @submit.prevent="addRound"
          >
            <label
              >Номер новой партии
              <input
                v-model.number="roundNumber"
                type="number"
                min="1"
                required /></label
            ><button>Добавить партию <UiIcon name="arrow-up-right" /></button>
          </form>
        </section>
      </div>
      <p
        v-if="
          canManageMeeting &&
          editableRounds.length &&
          !hasMinimumParticipants &&
          !resultId
        "
        class="form-panel muted"
      >
        Для добавления результатов нужно минимум
        {{ meeting.game.min_players }} записанных участников. Сейчас:
        {{ registeredCount }}.
      </p>
      <form
        v-if="
          canManageMeeting &&
          editableRounds.length &&
          (hasMinimumParticipants || resultId)
        "
        class="form-panel"
        @submit.prevent="saveResult"
      >
        <h3>{{ resultId ? "Изменить результат" : "Добавить результат" }}</h3>
        <p class="muted">
          Выберите партию и участника, укажите место и очки. Добавьте результат
          для каждого игрока.
        </p>
        <div class="form-grid">
          <v-select
            v-model="result.round"
            :disabled="Boolean(resultId)"
            :items="
              editableRounds.map((r) => ({
                title: `Партия № ${r.number}`,
                value: r.id,
              }))
            "
            label="Партия"
            required
            @update:model-value="result.participation = null"
          /><v-select
            v-model="result.participation"
            :disabled="Boolean(resultId) || !result.round"
            :items="
              eligibleParticipants.map((p) => ({
                title: p.player.username,
                value: p.id,
              }))
            "
            label="Участник"
            required
          /><v-text-field
            v-model.number="result.place"
            label="Место"
            type="number"
            min="1"
          /><v-text-field
            v-model.number="result.points"
            label="Очки"
            type="number"
          />
        </div>
        <v-btn type="submit" class="primary-btn compact">{{
          resultId ? "Сохранить результат" : "Добавить результат"
        }}</v-btn>
        <v-btn v-if="resultId" class="outline-btn" @click="resetResult">
          Отменить редактирование
        </v-btn>
      </form></template
    >
  </div>
</template>
