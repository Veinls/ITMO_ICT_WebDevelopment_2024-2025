# NORTH ASCENT — лабораторная работа № 2

Учебное Django-приложение для просмотра и бронирования горных туров. Подтверждённая заявка считается продажей; настоящие платежи не проводятся.

## Стек и структура

Python 3.13, Django 5.2, PostgreSQL 16, Jinja2, HTML/CSS, MkDocs. В `config/` расположены настройки, `core/` — модели, формы, представления, шаблоны и стили сайта, `../../../practical_works/Ulanova_Elizaveta/practice_automobiles/` — отдельный проект практик (`django_project_ulanova`, приложение `project_first_app`), `docs/index.md` — отчёт.

## Запуск сайта

Из папки лабораторной при запущенном Docker Desktop. Выполните:

```bash
docker compose up -d --build
docker compose exec web python manage.py seed_demo
docker compose exec web python manage.py createsuperuser
```


Сайт: http://127.0.0.1:8000/; заявки: `/account/`; управление: `/management/`; продажи: `/management/sales/`; Django Admin: `/admin/`. Команду создания администратора выполняют один раз.

`seed_demo` добавляет примеры и не меняет пароли существующих пользователей. Для новых примеров пользователей `demo1`–`demo3` задан пароль `DemoAscent2026!`. Если такие пользователи уже существовали, их пароли остаются прежними.

## Практические работы

Практический проект использует отдельную PostgreSQL-базу на том же сервере. Базу создают один раз; если она уже существует, пропустите первую команду.

```bash
docker compose exec db createdb -U north_ascent north_ascent_practice
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd ../../../practical_works/Ulanova_Elizaveta/practice_automobiles
python manage.py migrate
python manage.py seed_practice
python manage.py createsuperuser
python manage.py runserver 8001
```

Практики: http://127.0.0.1:8001/; админка практик: http://127.0.0.1:8001/admin/. Используйте только вымышленные паспортные данные.

## Проверка и отчёт

Из папки лабораторной:

```bash
docker compose exec web python manage.py check
docker compose exec web python manage.py makemigrations --check --dry-run
docker compose exec web python manage.py test
source .venv/bin/activate
mkdocs build --strict
mkdocs serve -a 127.0.0.1:8002
```

Для практик из `../../../practical_works/Ulanova_Elizaveta/practice_automobiles/`: `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Отчёт: http://127.0.0.1:8002/.

## Проверка и форматирование кода

Для разработки нужны Python и Node.js с npm. Установите инструменты один раз из папки лабораторной:

```bash
source .venv/bin/activate
pip install -r requirements-dev.txt
npm ci
```

Проверка Python, шаблонов и CSS:

```bash
ruff check .
ruff format --check .
djlint core/jinja2 --profile jinja --lint
djlint ../../../practical_works/Ulanova_Elizaveta/practice_automobiles/project_first_app/templates --profile django --lint
npm run lint:css
npm run check:css
```

Автоматическое форматирование:

```bash
ruff format .
djlint core/jinja2 --profile jinja --reformat
djlint ../../../practical_works/Ulanova_Elizaveta/practice_automobiles/project_first_app/templates --profile django --reformat
npm run format:css
```

Ruff проверяет и форматирует Python, djLint — HTML-шаблоны Jinja2 и Django, Stylelint проверяет CSS, Prettier форматирует CSS. Миграции исключены из форматирования Python.
