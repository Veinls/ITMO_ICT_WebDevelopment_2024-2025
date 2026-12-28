# «Свой ход» — клуб настольных игр

Лабораторная работа № 3. Django, Django REST Framework, Djoser, PostgreSQL.

Восемь таблиц предметной модели, CRUD, токенная авторизация, вложенные ответы 1:N и M:N, четыре аналитических запроса. Подробное описание: `docs/`, схема: `docs/assets/schema.png` (4800 × 2700, 300 dpi).

Swagger UI: http://127.0.0.1:8003/api/docs/; схема OpenAPI: http://127.0.0.1:8003/api/schema/. В Swagger нажмите **Authorize** и укажите `Token <auth_token>`, полученный через вход Djoser.

## Быстрый запуск через Docker

В терминале перейдите в эту папку и выполните:

```bash
cp .env.example .env
docker compose up --build -d
docker compose exec web python manage.py seed_demo --password 'Boardgame!demo42'
```

- API с веб-интерфейсом DRF: http://127.0.0.1:8003/api/
- Админка Django: http://127.0.0.1:8003/admin/
- Администратор демо: `club_admin`, пароль из команды выше.
- Обычные игроки: `alice`, `boris`, тот же пароль.

Команда демоданных не меняет пароли уже существующих пользователей. Миграции выполняются автоматически при запуске web. Соседняя лабораторная работа использует другие порты и отдельную базу.

## Повторный запуск и просмотр результата

Из папки `laboratory_work_3` выполните:

```bash
docker compose up --build -d
```

Короткая команда: `make up`. Проверить состояние: `docker compose ps`. Остановить сервисы без удаления данных: `docker compose down` или `make down`.

1. Откройте http://127.0.0.1:8003/api/ и нажмите **Log in**.
2. Войдите как `alice` или `club_admin`, пароль демонстрационных аккаунтов: `Boardgame!demo42`.
3. Перейдите в `meetings`, затем откройте встречу по её `id`, например http://127.0.0.1:8003/api/meetings/1/. Там видны вложенные участники, партии и результаты.
4. Посмотрите статистику: http://127.0.0.1:8003/api/analytics/.
5. Для таблиц с формами добавления и редактирования откройте http://127.0.0.1:8003/admin/ и войдите как `club_admin`.
6. Документация MkDocs запускается вместе с приложением: http://127.0.0.1:8004/.

Результат лабораторной - сервер REST API. Его можно просматривать и проверять в веб-интерфейсе DRF, админке Django или Postman. Отдельный пользовательский фронтенд относится к следующей лабораторной.

При первом запуске создайте демоданные командой из раздела выше. При повторном запуске они сохраняются в Docker-томе. Если демопользователи уже существовали с другим паролем, команда `seed_demo` их пароль не изменит.

## Локальный запуск Python

Нужен Python 3.10+; проверено на Python 3.13 и PostgreSQL 16.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
docker compose up -d db
python manage.py migrate
python manage.py init_practice_databases
python ../../../practical_works/Ulanova_Elizaveta/simple_drf_project/practice_3_1/manage.py migrate
python ../../../practical_works/Ulanova_Elizaveta/simple_drf_project/practice_3_1/manage.py run_practice_3_1
python ../../../practical_works/Ulanova_Elizaveta/simple_drf_project/practice_3_2/manage.py migrate
python ../../../practical_works/Ulanova_Elizaveta/simple_drf_project/practice_3_2/manage.py seed_warriors
python manage.py seed_demo --password 'Boardgame!demo42'
python manage.py runserver 127.0.0.1:8003
```

Вместо контейнера можно настроить свой PostgreSQL переменными в `.env`.

Для воспроизведения проверенного набора зависимостей используйте `pip install -r requirements.lock`.

## Проверки и документация

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test club
mkdocs build --strict -f ../mkdocs.yml
DOCS_SITE_URL=http://127.0.0.1:8004/ mkdocs serve -f ../mkdocs.yml -a 127.0.0.1:8004
```

В Docker проверки выполняются с префиксом `docker compose exec web`, например:

```bash
docker compose exec web python manage.py test club
docker compose exec web mkdocs build --strict -f /reports/mkdocs.yml
```

Для тестов пользователь PostgreSQL должен иметь право создавать тестовую БД. В контейнере оно уже есть. Документация после сборки находится в `../site/`; локальный сервер MkDocs — http://127.0.0.1:8004/.

## Структура

- `club/models.py` — модели, ограничения БД и бизнес-проверки.
- `club/serializers.py` — сериализация, вложенные объекты, проверка входных данных.
- `club/views.py` — CRUD, доступ, транзакции и аналитика.
- `club/migrations/` — создание таблиц через Django ORM.
- `club/tests.py` — интеграционные тесты, включая конкурентную запись.
- `club/management/commands/seed_demo.py` — демонстрационные данные.
- `docs/` — исходники отчёта ЛР3; `../mkdocs.yml` — общая конфигурация сайта ЛР1–ЛР3.

Приложение использует Django 5.2, как предыдущая лабораторная работа в этом репозитории. Версия Django 3 из исходной формулировки заменена на более новую; основные приёмы ORM и DRF сохраняются.

Практики 3.1 и 3.2 реализованы в папках `../../../practical_works/Ulanova_Elizaveta/simple_drf_project/practice_3_1` и `../../../practical_works/Ulanova_Elizaveta/simple_drf_project/practice_3_2`. Их отчёты находятся в `docs/practice31.md` и `docs/practice32.md`.

## Линтеры и автоматическая проверка

```bash
pip install -r requirements-dev.txt
make lint       # Ruff, проверка форматирования и Bandit
make format     # автоматические исправления Ruff и форматирование
make check      # линтеры, тесты PostgreSQL, Django и MkDocs
make hooks      # установить проверку перед коммитом
```

Хуки проверяют файлы `laboratory_work_3` и перенесённых практик в `practical_works/Ulanova_Elizaveta/simple_drf_project`; другие работы не затрагиваются. Ruff проверяет стиль, импорты, типичные ошибки, современные конструкции Python и упрощения. Bandit проверяет безопасность прикладного кода и настроек; тесты и сгенерированные миграции исключены из его проверки.

Для `make` используется активированный Python из виртуального окружения; при необходимости укажите `make check PYTHON=/путь/к/python`.

## Отчёт

Отчёт оформлен в MkDocs по образцу первой лабораторной: [docs/index.md](docs/index.md). Он доступен на http://127.0.0.1:8004/ после запуска сервисов.

Скриншоты выполненных запросов и проверок включены в отчёты. Изображения хранятся в `docs/assets/screenshots/`.

## Практики 3.1 и 3.2

Обе практики запускаются командой `docker compose up --build -d` вместе с лабораторной. Сервис `init_practices` создаёт две отдельные базы в том же PostgreSQL. `practice31` выполняет запросы и завершается с кодом 0; `warriors` запускает отдельный API на порту 8005. Завершение `init_practices` и `practice31` с кодом 0 — нормальное состояние.

- Практика 3.1: `../../../practical_works/Ulanova_Elizaveta/simple_drf_project/practice_3_1/registry/exercises.py`, сохранённые результаты `../../../practical_works/Ulanova_Elizaveta/simple_drf_project/practice_3_1/results.json`.
- Практика 3.2: http://127.0.0.1:8005/api/ — воины, профессии, навыки. Вход не требуется.
- Отчёты: http://127.0.0.1:8004/lab3/practice31/ и http://127.0.0.1:8004/lab3/practice32/.

```bash
# Практика 3.1: данные, фильтры, агрегация — отдельные блоки для скриншотов.
docker compose exec web python practice_3_1/manage.py run_practice_3_1 --section data
docker compose exec web python practice_3_1/manage.py run_practice_3_1 --section filters
docker compose exec web python practice_3_1/manage.py run_practice_3_1 --section aggregates
# Тесты практик.
docker compose exec web python practice_3_1/manage.py test registry
docker compose exec warriors python practice_3_2/manage.py test warriors
```

Всего 37 тестов: 24 основного API, 3 ORM-практики, 10 API воинов. Линтеры и `make check` охватывают все три проекта. При локальной разработке API воинов запускается отдельно: `python ../../../practical_works/Ulanova_Elizaveta/simple_drf_project/practice_3_2/manage.py runserver 127.0.0.1:8005`.

Файлы практик размещены по пути сдачи: `students/k3341/practical_works/Ulanova_Elizaveta/simple_drf_project/`. Внутри находятся `practice_3_1` и `practice_3_2`. Docker получает их через дополнительный контекст сборки; команды внутри контейнеров сохраняются. Для сборки нужны обе папки репозитория: лабораторная и практические работы.

## Публичный отчёт

Общий сайт: https://veinls.github.io/ITMO_ICT_WebDevelopment_2024-2025/.

Ссылка для сдачи ЛР3: https://veinls.github.io/ITMO_ICT_WebDevelopment_2024-2025/lab3/.

Сборка всех отчётов из папки ЛР3: `mkdocs build --strict -f ../mkdocs.yml`. Публикация: `mkdocs gh-deploy --strict -f ../mkdocs.yml` или `make publish`. Эта команда всегда собирает общий сайт и сохраняет отдельные страницы ЛР1, ЛР2 и ЛР3. Значения токенов из пользовательских снимков не включены в публичные материалы.
