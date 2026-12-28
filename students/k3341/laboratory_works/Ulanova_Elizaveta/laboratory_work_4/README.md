# ЛР4. Клиент клуба «Свой ход»

Vue 3, Vite, Vue Router и Vuetify; сервер — Django REST Framework из ЛР3.

## Запуск


```bash
docker compose up --build -d
docker compose exec web python manage.py seed_demo --password 'Boardgame!demo42'
```

Затем в каталоге `laboratory_work_4`:

```bash
npm ci
npm run dev -- --port 5183 --strictPort
```

Откройте http://127.0.0.1:5183/. Демоаккаунты: `alice`, `boris`, `club_admin`. Пароль задаётся при создании демоданных. API по умолчанию: `http://127.0.0.1:8003/api`.

## Проверка

```bash
npm run lint
npm run build
../laboratory_work_3/venv/bin/python ../laboratory_work_3/manage.py test club
../laboratory_work_3/venv/bin/mkdocs build --strict -f ../mkdocs.yml
```

