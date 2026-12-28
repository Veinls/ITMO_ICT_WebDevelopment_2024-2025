# Эндпоинты API

Все пути заканчиваются `/`. JSON передаётся с `Content-Type: application/json`. После входа нужен заголовок `Authorization: Token <auth_token>`.

Интерактивная документация Swagger UI доступна по адресу `http://127.0.0.1:8003/api/docs/`, схема OpenAPI — по `/api/schema/`. Чтобы выполнять запросы в Swagger, сначала вызовите `POST /api/auth/token/login/`, скопируйте `auth_token`, нажмите **Authorize** и введите `Token <auth_token>`. Для завершения работы вызовите `POST /api/auth/token/logout/`.

## Регистрация и вход — Djoser

| Метод | Путь | Назначение |
|---|---|---|
| POST | `/api/auth/users/` | Регистрация: `username`, `password`, `re_password`, необязательный `email` |
| POST | `/api/auth/token/login/` | Вход: `username`, `password`; ответ — `auth_token` |
| GET | `/api/auth/users/me/` | Текущий пользователь |
| PATCH | `/api/auth/users/me/` | Изменение своих данных |
| DELETE | `/api/auth/users/me/` | Удаление аккаунта, поле `current_password`; возможно только без защищённых зависимостей |
| POST | `/api/auth/token/logout/` | Удаление текущего токена |
| POST | `/api/auth/users/set_password/` | Смена пароля: `current_password`, `new_password` |
| POST | `/api/auth/users/set_username/` | Смена логина: `current_password`, `new_username` |

Пример регистрации:

```bash
curl -X POST http://127.0.0.1:8003/api/auth/users/   -H 'Content-Type: application/json'   -d '{"username":"new_player","password":"Boardgame!demo42","re_password":"Boardgame!demo42"}'
```

Пример входа:

```bash
curl -X POST http://127.0.0.1:8003/api/auth/token/login/   -H 'Content-Type: application/json'   -d '{"username":"new_player","password":"Boardgame!demo42"}'
```

Пример ответа: `{"auth_token":"..."}`. Подставьте значение токена в дальнейшие запросы.


## CRUD предметных сущностей

Для каждого ресурса доступны:

- `GET /api/<ресурс>/` — список, ответ с пагинацией: `count`, `next`, `previous`, `results`.
- `POST /api/<ресурс>/` — создание, ответ 201.
- `GET /api/<ресурс>/{id}/` — одна запись.
- `PUT /api/<ресурс>/{id}/` — полная замена изменяемых полей.
- `PATCH /api/<ресурс>/{id}/` — частичное изменение.
- `DELETE /api/<ресурс>/{id}/` — удаление, ответ 204.

| Ресурс | Поля создания | Кто изменяет |
|---|---|---|
| `players` | Необязательные `bio`, `experience_level`, `preferred_contact` | Владелец профиля, администратор; профиль всегда создаётся для текущего пользователя |
| `games` | `title`, `min_players`, `max_players`, `duration_minutes`; необязательные `description`, `min_age` | Администратор (`is_staff`) |
| `venues` | `name`, `address`, `capacity`; необязательный `description` | Администратор |
| `meetings` | `game`, `venue`, `title`, `starts_at`, `capacity`; необязательные `status`, `description` | Организатор, администратор |
| `participations` | `meeting`; необязательный `status` | Участник, организатор, администратор |
| `rounds` | `meeting`, `number`; необязательные `started_at`, `finished_at`, `status` | Организатор, администратор |
| `results` | `round`, `participation`; необязательные `points`, `place`, `status`, `note` | Организатор, администратор |

Идентификаторы связей передаются числами. Поля `user`, `organizer`, `player` устанавливаются сервером при создании соответствующих объектов. `registered_at` устанавливается автоматически. В профилях других игроков не отображается контакт для связи. Организатор может менять чужую запись, но создаёт через API только свою.

Новая встреча создаётся как заявка (`approval_status: pending`). Организатор и администратор видят её до рассмотрения, другие пользователи — только после подтверждения. Администратор отдельно отправляет `PATCH /api/meetings/{id}/` с `approval_status: approved` или `rejected`. Запись и партии доступны только для подтверждённой встречи. Изменить игру, площадку, время или вместимость после подтверждения нельзя; требуется новая заявка. Фактическую доступность ресурсов проверяет администратор вручную.

Для списка встреч есть фильтры: `/api/meetings/?game=1&venue=1&status=planned`. Пагинация: `?page=2` (25 записей на страницу).

## Последовательность запросов

Создать профиль после регистрации:

```http
POST /api/players/
Authorization: Token <auth_token>
Content-Type: application/json

{"bio":"Люблю стратегии","experience_level":"beginner"}
```

Создать встречу (идентификаторы игры и площадки нужно взять из каталогов):

```http
POST /api/meetings/
Authorization: Token <auth_token>
Content-Type: application/json

{"game":1,"venue":1,"title":"Вечер Каркассона","starts_at":"2026-12-25T18:00:00+03:00","capacity":5}
```

Записаться:

```http
POST /api/participations/
Authorization: Token <auth_token>
Content-Type: application/json

{"meeting":1}
```

Создать партию и результат (выполняет организатор):

```http
POST /api/rounds/
Authorization: Token <auth_token>
Content-Type: application/json

{"meeting":1,"number":1}
```

```http
POST /api/results/
Authorization: Token <auth_token>
Content-Type: application/json

{"round":1,"participation":1,"points":"83.00","place":1,"status":"finished"}
```

Завершить партию можно после добавления всех результатов:

```http
PATCH /api/rounds/1/
Authorization: Token <auth_token>
Content-Type: application/json

{"status":"completed","started_at":"2026-12-25T18:00:00+03:00","finished_at":"2026-12-25T18:45:00+03:00"}
```

## Вложенные GET-запросы

`GET /api/meetings/{id}/` возвращает игру, площадку, организатора, список `players` (M:N), записи `participations`, партии `rounds` (1:N) и результаты каждой партии. `players` содержит всех, кто когда-либо записался, включая отменённые записи; актуальный состав доступен отдельным запросом.

Сокращённая структура ответа:

```json
{
  "id": 1,
  "title": "Вечер Каркассона",
  "game": {"id": 1, "title": "Каркассон"},
  "venue": {"id": 1, "name": "Свой ход"},
  "players": [{"id": 2, "username": "alice"}],
  "participations": [{"id": 1, "player": {"id": 2, "username": "alice"}, "status": "registered"}],
  "rounds": [{"id": 1, "number": 1, "status": "planned", "results": []}]
}
```

`GET /api/meetings/{id}/participants/` возвращает массив вложенных профилей текущих участников без отменённых записей.

## Аналитика

Четыре отдельных эндпоинта выполняют по одному агрегационному ORM-запросу:

| Эндпоинт | Что считается |
|---|---|
| `GET /api/analytics/popular-games/` | Количество записей на встречи по игре без отменённых записей; это число участий, а не уникальных людей |
| `GET /api/analytics/meeting-occupancy/` | Количество записей и доля занятых мест каждой встречи в процентах |
| `GET /api/analytics/player-attendance/` | Посещения и неявки игрока; процент = посещения / (посещения + неявки) × 100; при отсутствии наблюдений — `null` |
| `GET /api/analytics/leaderboard/` | Число первых мест в завершённых партиях; учитываются только результаты со статусом `finished` |

Заполненность встреч и посещаемость доступны только администраторам (`is_staff`). Популярность игр и рейтинг доступны авторизованным участникам. Общий `GET /api/analytics/` доступен только администраторам и возвращает все четыре результата вместе, в массивах `popular_games`, `meeting_occupancy`, `player_attendance` и `leaderboard`.

## Статусы и ошибки

- Встреча и партия: `planned`, `active`, `completed`, `cancelled`.
- Запись: `registered`, `cancelled`, `attended`, `absent`. Два последних статуса назначает организатор или администратор. Игрок не может сбросить отметку посещения; после начала встречи менять статус записи может только организатор или администратор.
- Результат: `finished`, `withdrawn`, `disqualified`.
- Опыт: `beginner`, `amateur`, `experienced`.

HTTP 400 — некорректные данные или нарушение правил; 401 — отсутствует/неверен токен; 403 — нет прав; 404 — объект не найден; 409 — удалению мешают связанные записи с `PROTECT`.

При редактировании записи нельзя менять встречу и игрока, у партии — встречу, у результата — партию и запись участника. 
