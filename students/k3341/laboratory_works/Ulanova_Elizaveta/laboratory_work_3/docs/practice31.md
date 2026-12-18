# Практика 3.1. Запросы Django ORM

**Выполнила:** Уланова Елизавета Эдуардовна, группа K3341, номер в журнале 33.

## Цель работы

Освоить создание объектов, связи M:N, фильтрацию, агрегацию, аннотацию и сортировку средствами Django ORM.

## 1. Создание объектов

**Задание:** воспользоваться проектом практики 2.1, создать 6–7 владельцев и 5–6 автомобилей, назначить каждому владельцу удостоверение и от 1 до 3 машин.

В `../../../practical_works/Ulanova_Elizaveta/simple_drf_project/practice_3_1` используются модели `Owner`, `Car`, `DrivingLicence` и `Ownership` из практики 2.1. Их предметная схема и миграции сохранены. Связь `Owner.cars` проходит через `Ownership`; обратные имена — `Car.owners`, `Owner.ownerships` и `Owner.licences`.

Команда `run_practice_3_1` вызывает `create_data()` из `registry/exercises.py`. Объекты создаются через `get_or_create`, поэтому повторный запуск не добавляет дубликатов. В `Ownership` явно записываются даты начала и окончания владения. Для общей машины используются непересекающиеся исторические периоды.

```bash
docker compose exec web python practice_3_1/manage.py run_practice_3_1 --section data
```

Создано **7 владельцев, 6 автомобилей, 7 удостоверений и 11 записей владения**. Число машин у владельцев: 2, 1, 2, 1, 1, 1, 3. Автомобили используются в истории нескольких владельцев, поэтому число записей владения больше числа машин.

![Фрагмент списка созданных владельцев](assets/screenshots/11a-data.png)

*Рисунок 1 — фрагмент списка созданных владельцев.*


## 2. Пять запросов фильтрации

**Задание:** выбрать машины заданной марки, владельцев по имени, удостоверение случайного владельца по id, владельцев красных машин и владельцев, начавших владеть машиной в выбранном году.

```python
from secrets import choice
from registry.models import Car, DrivingLicence, Owner

owners = Owner.objects.filter(username__startswith="p31_owner_")
cars = Car.objects.filter(registration_number__startswith="P31-")

# 1. Все Toyota.
cars.filter(brand="Toyota")

# 2. Владельцы с именем Олег.
owners.filter(first_name="Олег")

# 3. Случайный владелец и его удостоверение как объект модели.
owner_id = choice(list(owners)).id
licence = DrivingLicence.objects.get(owner_id=owner_id)

# 4. Владельцы красных автомобилей без повторов.
owners.filter(ownerships__car__color="красный").distinct()

# 5. Владельцы, начавшие владеть машиной в 2010 году.
owners.filter(ownerships__start_date__year=2010).distinct()
```

```bash
docker compose exec web python practice_3_1/manage.py run_practice_3_1 --section filters
```

Получены 2 машины Toyota, 2 владельца с именем Олег, удостоверение выбранного владельца, 3 владельца красных машин и 1 владелец с началом владения в 2010 году. Выбор владельца в третьем запросе случаен; возвращаемое удостоверение соответствует его id.

![Toyota, владельцы по имени Олег и удостоверение выбранного владельца](assets/screenshots/12a-filters.png)

*Рисунок 2 — toyota, владельцы по имени Олег и удостоверение выбранного владельца.*


## 3. Пять запросов агрегации и сортировки

**Задание:** найти самое старое удостоверение, позднюю дату владения выбранной моделью, число машин по владельцам и маркам, отсортировать владельцев по выдаче удостоверений без повторов.

```python
from django.db.models import Count, Max, Min
from registry.models import Ownership

ownerships = Ownership.objects.filter(owner__in=owners, car__in=cars)

# 1. Дата выдачи самого старого удостоверения.
DrivingLicence.objects.filter(owner__in=owners).aggregate(oldest_issue_date=Min("issue_date"))

# 2. Наиболее поздние даты начала и окончания владения Toyota Camry.
ownerships.filter(car__model="Camry").aggregate(
    latest_start=Max("start_date"), latest_end=Max("end_date")
)

# 3. Число разных машин у каждого владельца в истории владения.
owners.annotate(car_count=Count("cars", distinct=True))

# 4. Количество машин каждой марки.
cars.values("brand").annotate(car_count=Count("id")).order_by("brand")

# 5. Сортировка владельцев по дате выдачи без повторов.
owners.annotate(first_issue_date=Min("licences__issue_date")).order_by(
    "first_issue_date", "id"
).distinct()
```

```bash
docker compose exec web python practice_3_1/manage.py run_practice_3_1 --section aggregates
```

Самое старое удостоверение выдано **15.03.2005**. Для Camry наиболее позднее начало владения — **01.01.2022**, окончание — **01.01.2023**. По маркам получены Toyota — 2, Lada — 2, Honda — 1, Kia — 1. Отсортированы все 7 владельцев без повторов. Для сортировки берётся минимальная дата удостоверения владельца, что сохраняет однозначный порядок и при нескольких удостоверениях.

![Самое старое удостоверение, поздние даты владения Camry и начало подсчёта машин по владельцам](assets/screenshots/13a-aggregates.png)

*Рисунок 3 — самое старое удостоверение, поздние даты владения Camry и начало подсчёта машин по владельцам.*


## Результаты и вывод

Все три задания выполнены: созданы связанные объекты, написаны пять запросов фильтрации и пять запросов агрегации/сортировки. Фактический полный вывод сохранён в `../../../practical_works/Ulanova_Elizaveta/simple_drf_project/practice_3_1/results.json`; код находится в `registry/exercises.py`. Три автоматических теста проверяют объём данных, распределение машин, повторный запуск и результаты всех десяти запросов.

```bash
docker compose exec web python practice_3_1/manage.py test registry
```

Связи M:N позволяют обращаться к автомобилям владельца через `owner.cars`, а к дополнительным полям отношения — через промежуточную модель. `distinct()` исключает повторы, `annotate()` добавляет вычисления каждой записи, `aggregate()` возвращает итог по выборке.

![Успешное выполнение трёх тестов практики 3.1](assets/screenshots/20a-practice-tests.png)

*Рисунок 4 — успешное выполнение трёх тестов практики 3.1.*
