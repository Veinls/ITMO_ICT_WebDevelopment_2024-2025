# Реализация и запросы ORM

## Модели и нормализация

`club/models.py` определяет семь собственных моделей, восьмая — стандартный пользователь Django. `ForeignKey` задаёт связи 1:N, `OneToOneField` — связь аккаунта с профилем.

```python
players = models.ManyToManyField(Player, through="Participation", related_name="meetings")
```

## Сериализация

`CleanModelSerializer` проверяет копию объекта и вызывает `full_clean()` перед сохранением, включая частичное обновление PATCH. Проверяются ограничения полей, уникальность и правила метода `clean()`. Ошибки Django преобразуются в ответы DRF с HTTP 400.

`MeetingDetailSerializer` включает вложенные сериализаторы. Метод `get_serializer_class()` выбирает его для детального GET, а для записи использует сериализатор с идентификаторами связей. Поэтому вложенный ответ не усложняет входной JSON.

## Транзакции

Методы изменения API обёрнуты в `transaction.atomic()`. Перед проверками сериализаторов берётся транзакционная advisory-блокировка PostgreSQL. Все предметные изменения API выполняются последовательно. Для учебного приложения это простой способ избежать двух успешных записей на последнее место и гонок с изменением вместимости.

Ограничения `CHECK`, `UNIQUE` и внешние ключи дополнительно защищают данные на уровне PostgreSQL. Сравнения нескольких таблиц проверяются логикой приложения.

## Права доступа

Доступ к API требует авторизации. Игры и площадки меняет `is_staff`. Создатель встречи становится организатором. Профиль и запись участника связаны с текущим пользователем, поэтому нельзя передать чужой `user` или `player` при создании. Внешние ключи с `PROTECT` препятствуют удалению используемой игры, площадки, организатора и записи с результатами.

## Примеры related_name и M:N

Выполнять в `python manage.py shell` после создания демоданных:

```python
from django.db.models import Count, Q
from club.models import BoardGame, Meeting, Participation, Player

# Обратная связь: все встречи одной игры.
game = BoardGame.objects.first()
game.meetings.all()

# Встречи, организованные игроком.
player = Player.objects.first()
player.organized_meetings.all()

# M:N: все встречи игрока и все игроки встречи.
player.meetings.all()
meeting = Meeting.objects.first()
meeting.players.all()

# Запись с дополнительными полями промежуточной таблицы.
# В приложении это действие выполняется через сериализатор и транзакцию API.
Participation.objects.filter(meeting=meeting, player=player).values("status", "registered_at")

# Игры, в которые записывался определённый игрок.
BoardGame.objects.filter(meetings__participations__player=player).distinct()

# Агрегация через обратную связь.
Meeting.objects.annotate(
    registered=Count(
        "participations",
        filter=~Q(participations__status="cancelled"),
    )
).values("title", "registered")
```

`select_related()` загружает одиночные связи SQL-соединением. `prefetch_related()` заранее загружает коллекции участников, партий и результатов. Это предотвращает отдельный запрос для каждой строки вложенного ответа.

Четыре аналитических запроса реализованы в `AnalyticsView`. Для подсчёта используются `Count`, фильтрующие `Q`, выражения `F`, приведение `Cast` и `NullIf` для защиты от деления на ноль.

Отдельные задания практик выполнены и описаны в [практике 3.1](practice31.md) и [практике 3.2](practice32.md).
