# Практика 3.1 — запросы Django ORM

Используются модели и миграции проекта практики 2.1 из `laboratory_work_2/practice_automobiles/registry`, скопированные без изменения предметной схемы. Предыдущая лабораторная не изменяется. Данные практики находятся в отдельной БД PostgreSQL `<POSTGRES_DB>_practice31`.

Из корня `laboratory_work_3`:

```bash
docker compose up --build -d
docker compose exec web python practice_3_1/manage.py run_practice_3_1
# Отдельные разделы для просмотра и скриншотов:
docker compose exec web python practice_3_1/manage.py run_practice_3_1 --section data
docker compose exec web python practice_3_1/manage.py run_practice_3_1 --section filters
docker compose exec web python practice_3_1/manage.py run_practice_3_1 --section aggregates
docker compose exec web python practice_3_1/manage.py test registry
```

Сервис `practice31` также однократно выполняет запросы при запуске Compose; состояние Exited (0) означает успешное завершение, а не ошибку. Повторный запуск команды не дублирует данные.

Исходник запросов: `registry/exercises.py`. Сохранённый фактический вывод: `results.json`. Полный отчёт и объяснения: `../../../../laboratory_works/Ulanova_Elizaveta/laboratory_work_3/docs/practice31.md`.

Создаются 7 владельцев, 6 машин, 7 удостоверений и 11 исторических записей владения. Каждый владелец получает 1–3 машины. Реализованы все пять фильтров и пять запросов агрегации/сортировки из задания.
