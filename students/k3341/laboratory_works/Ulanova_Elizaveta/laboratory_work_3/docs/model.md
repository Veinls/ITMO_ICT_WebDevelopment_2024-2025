# Модель данных и нормализация

![Схема базы данных клуба настольных игр](assets/schema.png)

[Открыть PNG в полном разрешении](assets/schema.png). Размер: 4800 × 2700, 300 dpi. Изображение подходит для вставки в отчёт на альбомную страницу.

## Словарь данных

Имена таблиц и SQL-типы ниже получены из реализованных моделей. Все внешние ключи обязательны. Поля строкового типа с `blank=True` допускают пустую строку, а не NULL.

### Пользователь Django — `auth_user`

| Поле | Тип PostgreSQL | Ограничения |
|---|---|---|
| `id` | `integer` | PK, может быть пустым |
| `password` | `varchar(128)` | — |
| `last_login` | `timestamp with time zone` | NULL |
| `is_superuser` | `boolean` | — |
| `username` | `varchar(150)` | UNIQUE |
| `first_name` | `varchar(150)` | может быть пустым |
| `last_name` | `varchar(150)` | может быть пустым |
| `email` | `varchar(254)` | может быть пустым |
| `is_staff` | `boolean` | — |
| `is_active` | `boolean` | — |
| `date_joined` | `timestamp with time zone` | — |

### Профиль игрока — `club_player`

| Поле | Тип PostgreSQL | Ограничения |
|---|---|---|
| `id` | `bigint` | PK, может быть пустым |
| `user_id` | `integer` | UNIQUE, FK → auth_user |
| `bio` | `text` | может быть пустым |
| `experience_level` | `varchar(20)` | — |
| `preferred_contact` | `varchar(150)` | может быть пустым |

### Настольная игра — `club_boardgame`

| Поле | Тип PostgreSQL | Ограничения |
|---|---|---|
| `id` | `bigint` | PK, может быть пустым |
| `title` | `varchar(150)` | — |
| `description` | `text` | может быть пустым |
| `min_players` | `smallint` | — |
| `max_players` | `smallint` | — |
| `duration_minutes` | `smallint` | — |
| `min_age` | `smallint` | — |

### Площадка — `club_venue`

| Поле | Тип PostgreSQL | Ограничения |
|---|---|---|
| `id` | `bigint` | PK, может быть пустым |
| `name` | `varchar(150)` | — |
| `address` | `varchar(250)` | — |
| `capacity` | `smallint` | — |
| `description` | `text` | может быть пустым |

### Игровая встреча — `club_meeting`

| Поле | Тип PostgreSQL | Ограничения |
|---|---|---|
| `id` | `bigint` | PK, может быть пустым |
| `game_id` | `bigint` | FK → club_boardgame |
| `venue_id` | `bigint` | FK → club_venue |
| `organizer_id` | `bigint` | FK → club_player |
| `title` | `varchar(150)` | — |
| `starts_at` | `timestamp with time zone` | — |
| `capacity` | `smallint` | — |
| `status` | `varchar(20)` | — |
| `description` | `text` | может быть пустым |

### Запись игрока — `club_participation`

| Поле | Тип PostgreSQL | Ограничения |
|---|---|---|
| `id` | `bigint` | PK, может быть пустым |
| `meeting_id` | `bigint` | FK → club_meeting |
| `player_id` | `bigint` | FK → club_player |
| `status` | `varchar(20)` | — |
| `registered_at` | `timestamp with time zone` | может быть пустым |

### Партия — `club_gameround`

| Поле | Тип PostgreSQL | Ограничения |
|---|---|---|
| `id` | `bigint` | PK, может быть пустым |
| `meeting_id` | `bigint` | FK → club_meeting |
| `number` | `smallint` | — |
| `started_at` | `timestamp with time zone` | NULL |
| `finished_at` | `timestamp with time zone` | NULL |
| `status` | `varchar(20)` | — |

### Результат партии — `club_roundresult`

| Поле | Тип PostgreSQL | Ограничения |
|---|---|---|
| `id` | `bigint` | PK, может быть пустым |
| `round_id` | `bigint` | FK → club_gameround |
| `participation_id` | `bigint` | FK → club_participation |
| `points` | `numeric(10, 2)` | NULL |
| `place` | `smallint` | NULL |
| `status` | `varchar(20)` | — |
| `note` | `varchar(250)` | может быть пустым |

## Связи

| Родитель | Потомок | Связь / related_name |
|---|---|---|
| `auth_user` | `club_player` | 1:0..1, `user.player` |
| `club_boardgame` | `club_meeting` | 1:N, `game.meetings` |
| `club_venue` | `club_meeting` | 1:N, `venue.meetings` |
| `club_player` | `club_meeting` | 1:N как организатор, `player.organized_meetings` |
| `club_player` | `club_participation` | 1:N, `player.participations` |
| `club_meeting` | `club_participation` | 1:N, `meeting.participations` |
| `club_meeting` | `club_gameround` | 1:N, `meeting.rounds` |
| `club_gameround` | `club_roundresult` | 1:N, `round.results` |
| `club_participation` | `club_roundresult` | 1:N, `participation.results` |

Связь игроков со встречами — M:N через `Participation`; в Django она доступна как `meeting.players` и `player.meetings`. У `ManyToManyField` нет отдельного столбца в таблице встречи.

Составные ограничения уникальности:

- `participation`: `(meeting_id, player_id)`.
- `gameround`: `(meeting_id, number)`.
- `roundresult`: `(round_id, participation_id)`.

## Нормализация до 3НФ

**Первая нормальная форма.** Все значения атомарны. Встреча не содержит списков игроков или партий в текстовом поле. Каждая запись имеет первичный ключ.

**Вторая нормальная форма.** Атрибуты промежуточных сущностей относятся ко всему составному естественному ключу: статус записи — к паре встреча/игрок, результат — к паре партия/участие. Имя игрока и описание встречи не продублированы в этих таблицах.

**Третья нормальная форма.** Нет хранения неключевых атрибутов через другие неключевые атрибуты: адрес площадки находится только у площадки, параметры игры — у игры, сведения аккаунта — у пользователя. Во встрече остаются внешние ключи. Для принятых предметных правил схема соответствует 3НФ.

Вместимость площадки и лимит встречи описывают разные факты: на большой площадке можно провести маленькую встречу. Место игрока фиксируется согласно правилам игры и не обязательно вычисляется из очков. Счётчики записей, свободных мест и побед не хранятся — их вычисляют запросы.

Фиксированные статусы и уровни опыта реализованы перечислениями `TextChoices`. Отдельные справочники для них не нужны, пока пользователи не должны редактировать эти наборы.

## Целостность и удаление

- Положительные размеры, лимиты и номера; `max_players >= min_players`.
- Время окончания партии не раньше начала.
- Лимит встречи не больше вместимости площадки и не меньше числа существующих записей.
- Запись на встречу не дублируется и не превышает лимит.
- Результат ссылается на участника той же встречи; отменённые записи не участвуют.
- Число результатов при завершении партии соответствует лимитам игры.
- Нельзя задним числом менять лимиты игры при наличии партий.

Удаление встречи каскадно удаляет её партии и записи, если этому не мешает защита связей. При наличии результатов удаление встречи блокируется: сначала нужно удалить результаты. Игра и площадка защищены от удаления, пока на них ссылаются встречи. Игрок защищён, если он организатор или участник; запись защищена, пока существуют результаты. Удаление используется с учётом зависимостей: сначала результаты, затем записи/партии и встреча.

Таблицы создаются миграциями Django: `python manage.py migrate`. Миграция предметной модели находится в `club/migrations/0001_initial.py`; стандартные миграции Django создают служебные таблицы.
