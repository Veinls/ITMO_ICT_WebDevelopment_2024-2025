# Практические работы 3.1 и 3.2

Папка сдачи: `students/k3341/practical_works/Ulanova_Elizaveta/simple_drf_project`.

- `practice_3_1` — проект автомобилей и запросы Django ORM, результаты в `practice_3_1/results.json`.
- `practice_3_2` — API воинов, профессий и навыков.

Отчёты и общая конфигурация Docker находятся в `../../../laboratory_works/Ulanova_Elizaveta/laboratory_work_3/` относительно этой папки.

Из папки лабораторной запуск выполняется как прежде:

```bash
docker compose up --build -d
```

Из этой папки можно запустить тот же набор сервисов:

```bash
docker compose -f ../../../laboratory_works/Ulanova_Elizaveta/laboratory_work_3/compose.yaml up --build -d
```

API воинов: http://127.0.0.1:8005/api/. Отчёты: http://127.0.0.1:8004/lab3/practice31/ и http://127.0.0.1:8004/lab3/practice32/.

Для локального запуска используйте `python practice_3_1/manage.py ...` и `python practice_3_2/manage.py ...`. Настройки читают `.env` этой папки, затем `.env` лабораторной как запасной вариант. Линтеры и тесты обеих практик включены в `make check` из папки лабораторной.
