# Практика 3.2 — REST API воинов

Отдельный Django-проект с моделями Profession, Skill, Warrior и SkillOfWarrior. PostgreSQL-база: `<POSTGRES_DB>_practice32`. Веб-интерфейс DRF: http://127.0.0.1:8005/api/.

Из корня `laboratory_work_3`:

```bash
docker compose up --build -d
docker compose exec warriors python practice_3_2/manage.py test warriors
```

При старте сервиса `warriors` выполняются миграции и команда `seed_warriors`. Создаются 3 воина, 2 профессии, 3 навыка и 6 связей с уровнями освоения. Повторный запуск не дублирует демоданные. Учебные эндпоинты открыты без входа; Djoser и права доступа основной лабораторной доступны в приложении клуба на порту 8003.

| Метод | URL | Назначение |
|---|---|---|
| GET, POST | `/api/skills/` | Просмотр и добавление навыков через APIView |
| GET, POST | `/api/professions/` | Профессии через ListCreateAPIView |
| POST | `/api/professions/create/` | Создание профессии через APIView |
| GET | `/api/warriors/basic/` | Пример списка через APIView |
| GET, POST | `/api/warriors/` | Вложенный список и создание воинов |
| GET | `/api/warriors/professions/` | Воины и профессии одним ответом |
| GET | `/api/warriors/skills/` | Воины и навыки одним ответом |
| GET, PUT, PATCH, DELETE | `/api/warriors/<id>/` | Просмотр, изменение и удаление воина |

Тела запросов — обычные JSON-объекты. Для навыка также поддерживается оболочка `{"skill": {"title": "Git"}}`, для профессии — `{"profession": {"title": "Тестировщик", "description": "Проверяет ПО"}}`, как в примере практики.

При создании/изменении воина поле `skills` принимает массив `[{"skill": 1, "level": 10}]`. При чтении возвращаются `skill` — вложенные навыки, `skill_levels` — уровни их освоения, `profession` — полная профессия. Если при PATCH поле skills пропущено, связи сохраняются; пустой массив удаляет их.

Полный отчёт: `../../../../laboratory_works/Ulanova_Elizaveta/laboratory_work_3/docs/practice32.md`.
