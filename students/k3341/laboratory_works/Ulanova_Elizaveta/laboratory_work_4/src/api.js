import { reactive } from "vue";

export const session = reactive({
  token: localStorage.getItem("club_token") || "",
  user: null,
  player: null,
});

const base = import.meta.env.VITE_API_URL || "http://127.0.0.1:8003/api";

const fieldLabels = {
  username: "Имя пользователя",
  password: "Пароль",
  re_password: "Повтор пароля",
  current_password: "Текущий пароль",
  new_password: "Новый пароль",
  new_username: "Новое имя пользователя",
  email: "Электронная почта",
  title: "Название",
  name: "Название",
  description: "Описание",
  address: "Адрес",
  game: "Игра",
  venue: "Площадка",
  starts_at: "Дата и время",
  capacity: "Количество мест",
  meeting: "Встреча",
  player: "Игрок",
  participation: "Участник",
  round: "Партия",
  number: "Номер партии",
  place: "Место",
  points: "Очки",
  status: "Статус",
  min_players: "Минимум игроков",
  max_players: "Максимум игроков",
  duration_minutes: "Продолжительность",
  min_age: "Возраст",
  bio: "О себе",
  experience_level: "Опыт",
  preferred_contact: "Контакт для связи",
};

function formatErrors(data) {
  if (typeof data === "string") return data;
  if (Array.isArray(data)) return data.map(formatErrors).join(" ");
  if (!data || typeof data !== "object") return "Не удалось выполнить запрос.";

  return Object.entries(data)
    .map(([field, value]) => {
      const message = formatErrors(value);
      const label = fieldLabels[field] || field;

      return field === "detail" || field === "non_field_errors"
        ? message
        : `${label}: ${message}`;
    })
    .join(" ");
}

export async function api(path, options = {}) {
  const headers = { ...options.headers };

  if (options.body) headers["Content-Type"] = "application/json";
  if (session.token) headers.Authorization = `Token ${session.token}`;

  let response;

  try {
    response = await fetch(`${base}${path}`, { ...options, headers });
  } catch {
    throw new Error("Не удалось связаться с сервером. Попробуйте ещё раз.");
  }
  const data =
    response.status === 204 ? null : await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(formatErrors(data));
  }

  return data;
}

export async function list(path) {
  const data = await api(path);

  if (Array.isArray(data)) return data;

  const items = [...data.results];
  let next = data.next;

  while (next) {
    const url = new URL(next);
    const page = await api(url.pathname.replace(/^\/api/, "") + url.search);

    items.push(...page.results);
    next = page.next;
  }

  return items;
}

export async function loadSession() {
  if (!session.token) return;

  try {
    session.user = await api("/auth/users/me/");
    const players = await list("/players/");

    const player = players.find(
      (item) => item.username === session.user.username,
    );

    session.player = player ? await api(`/players/${player.id}/`) : null;
  } catch (error) {
    session.token = "";
    session.user = null;
    session.player = null;
    localStorage.removeItem("club_token");
    throw error;
  }
}

export function setToken(token) {
  session.token = token;
  localStorage.setItem("club_token", token);
}

export function clearSession() {
  session.token = "";
  session.user = null;
  session.player = null;
  localStorage.removeItem("club_token");
}
