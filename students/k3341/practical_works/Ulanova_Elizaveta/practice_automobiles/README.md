# Практики 2.1–2.3. Автовладельцы

Проект `django_project_ulanova`, приложение `project_first_app`.

Из папки лабораторной работы 2 сначала запустить PostgreSQL: `docker compose up -d db`. Один раз создать базу: `docker compose exec db createdb -U north_ascent north_ascent_practice` (если уже существует — пропустить).

Из этой папки:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_practice
python manage.py createsuperuser
python manage.py runserver 8001
```

Сайт: http://127.0.0.1:8001/. Админка: http://127.0.0.1:8001/admin/. Дополнительные поля пользователя заполнять вымышленными данными. Пароли существующих пользователей команда `seed_practice` не изменяет.

Отчёт и скриншоты находятся в `../../../laboratory_works/Ulanova_Elizaveta/laboratory_work_2/docs/`.
