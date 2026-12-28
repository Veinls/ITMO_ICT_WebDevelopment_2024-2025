# ЛР4. Клиент клуба «Свой ход»

Vue 3, Vite, Vue Router и Vuetify; сервер — Django REST Framework из соседней ЛР3.

## Запуск

В каталоге `../laboratory_work_3` запустите сервер и создайте демоданные по инструкции в его README:

```bash
docker compose up --build -d
docker compose exec web python manage.py seed_demo --password 'Boardgame!demo42'
```

Затем в каталоге `laboratory_work_4`:

```bash
npm ci
npm run dev -- --port 5183 --strictPort
```

Откройте http://127.0.0.1:5183/. Демоаккаунты: `alice`, `boris`, `club_admin`. Пароль задаётся при создании демоданных; для существующих аккаунтов команда его не меняет. API по умолчанию: `http://127.0.0.1:8003/api`; другой адрес можно задать в `VITE_API_URL`.

## Проверка

```bash
npm run lint
npm run build
../laboratory_work_3/venv/bin/python ../laboratory_work_3/manage.py test club
../laboratory_work_3/venv/bin/mkdocs build --strict -f ../mkdocs.yml
```

Отчёт и снимки интерфейса находятся в `docs/`. Список интерфейсов необходимо согласовать с преподавателем; личная защита или видео выполняются отдельно.
