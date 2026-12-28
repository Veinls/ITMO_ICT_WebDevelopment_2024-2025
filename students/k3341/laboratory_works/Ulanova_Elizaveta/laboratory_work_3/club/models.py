from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q


class Player(models.Model):
    class Level(models.TextChoices):
        BEGINNER = "beginner", "Новичок"
        AMATEUR = "amateur", "Любитель"
        EXPERIENCED = "experienced", "Опытный"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="player"
    )
    bio = models.TextField(blank=True)
    experience_level = models.CharField(
        max_length=20, choices=Level.choices, default=Level.BEGINNER
    )
    preferred_contact = models.CharField(max_length=150, blank=True)

    def __str__(self):
        return self.user.username


class BoardGame(models.Model):
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    min_players = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    max_players = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    duration_minutes = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    min_age = models.PositiveSmallIntegerField(default=0)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(min_players__gte=1)
                & Q(max_players__gte=F("min_players"))
                & Q(duration_minutes__gte=1),
                name="valid_game_limits",
            )
        ]

    def __str__(self):
        return self.title


class Venue(models.Model):
    name = models.CharField(max_length=150)
    address = models.CharField(max_length=250)
    capacity = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    description = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(capacity__gte=1), name="positive_venue_capacity")
        ]

    def clean(self):
        if self.pk and self.meetings.filter(capacity__gt=self.capacity).exists():
            raise ValidationError(
                {"capacity": "У площадки есть встречи с большим лимитом участников."}
            )

    def __str__(self):
        return self.name


class Meeting(models.Model):
    class Status(models.TextChoices):
        PLANNED = "planned", "Запланирована"
        ACTIVE = "active", "Идёт"
        COMPLETED = "completed", "Завершена"
        CANCELLED = "cancelled", "Отменена"

    class Approval(models.TextChoices):
        PENDING = "pending", "На рассмотрении"
        APPROVED = "approved", "Подтверждена"
        REJECTED = "rejected", "Отклонена"

    approval_status = models.CharField(
        max_length=20, choices=Approval.choices, default=Approval.PENDING
    )
    game = models.ForeignKey(BoardGame, on_delete=models.PROTECT, related_name="meetings")
    venue = models.ForeignKey(Venue, on_delete=models.PROTECT, related_name="meetings")
    organizer = models.ForeignKey(
        Player, on_delete=models.PROTECT, related_name="organized_meetings"
    )
    players = models.ManyToManyField(Player, through="Participation", related_name="meetings")
    title = models.CharField(max_length=150)
    starts_at = models.DateTimeField()
    capacity = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLANNED)
    description = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(capacity__gte=1), name="positive_meeting_capacity")
        ]

    def clean(self):
        if (
            self.game_id
            and self.capacity is not None
            and not (self.game.min_players <= self.capacity <= self.game.max_players)
        ):
            raise ValidationError(
                {
                    "capacity": f"Для этой игры допустимо от {self.game.min_players} до {self.game.max_players} игроков."
                }
            )
        if self.venue_id and self.capacity > self.venue.capacity:
            raise ValidationError({"capacity": "Лимит встречи превышает вместимость площадки."})
        if self.pk:
            if self.participations.exclude(status="cancelled").count() > self.capacity:
                raise ValidationError({"capacity": "Лимит меньше числа записей."})
            old = Meeting.objects.get(pk=self.pk)
            if old.game_id != self.game_id and self.rounds.exists():
                raise ValidationError({"game": "Нельзя менять игру после создания партий."})

    def __str__(self):
        return self.title


class Participation(models.Model):
    class Status(models.TextChoices):
        REGISTERED = "registered", "Записан"
        CANCELLED = "cancelled", "Отменил"
        ATTENDED = "attended", "Посетил"
        ABSENT = "absent", "Не пришёл"

    meeting = models.ForeignKey(Meeting, on_delete=models.CASCADE, related_name="participations")
    player = models.ForeignKey(Player, on_delete=models.PROTECT, related_name="participations")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.REGISTERED)
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["meeting", "player"], name="unique_meeting_player")
        ]

    def clean(self):
        if not self.meeting_id:
            return
        if self.status != self.Status.CANCELLED:
            occupied = (
                self.meeting.participations.exclude(pk=self.pk).exclude(status="cancelled").count()
            )
            if occupied >= self.meeting.capacity:
                raise ValidationError({"meeting": "Свободных мест нет."})
        if (
            self.pk
            and self.status in [self.Status.CANCELLED, self.Status.ABSENT]
            and self.results.exists()
        ):
            raise ValidationError({"status": "У участника уже есть результаты партий."})


class GameRound(models.Model):
    class Status(models.TextChoices):
        PLANNED = "planned", "Запланирована"
        ACTIVE = "active", "Идёт"
        COMPLETED = "completed", "Завершена"
        CANCELLED = "cancelled", "Отменена"

    meeting = models.ForeignKey(Meeting, on_delete=models.CASCADE, related_name="rounds")
    number = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLANNED)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["meeting", "number"], name="unique_round_number"),
            models.CheckConstraint(condition=Q(number__gte=1), name="positive_round_number"),
            models.CheckConstraint(
                condition=Q(finished_at__isnull=True)
                | Q(started_at__isnull=False, finished_at__gte=F("started_at")),
                name="valid_round_times",
            ),
        ]

    def clean(self):
        if self.status in [self.Status.ACTIVE, self.Status.COMPLETED] and not self.started_at:
            raise ValidationError({"started_at": "Укажите начало партии."})
        if self.status == self.Status.COMPLETED:
            if not self.finished_at:
                raise ValidationError({"finished_at": "Укажите окончание партии."})
            count = self.results.count() if self.pk else 0
            game = self.meeting.game
            if not game.min_players <= count <= game.max_players:
                raise ValidationError(
                    {"status": "Число результатов не соответствует ограничениям игры."}
                )
            if self.results.filter(status="finished", place__isnull=True).exists():
                raise ValidationError({"status": "Укажите места завершивших партию игроков."})


class RoundResult(models.Model):
    class Status(models.TextChoices):
        FINISHED = "finished", "Завершил"
        WITHDRAWN = "withdrawn", "Выбыл"
        DISQUALIFIED = "disqualified", "Дисквалифицирован"

    round = models.ForeignKey(GameRound, on_delete=models.CASCADE, related_name="results")
    participation = models.ForeignKey(
        Participation, on_delete=models.PROTECT, related_name="results"
    )
    points = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    place = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1)]
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.FINISHED)
    note = models.CharField(max_length=250, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["round", "participation"], name="unique_round_participant"
            ),
            models.CheckConstraint(
                condition=Q(place__isnull=True) | Q(place__gte=1), name="positive_result_place"
            ),
        ]

    def clean(self):
        if not self.round_id or not self.participation_id:
            return
        if self.round.meeting_id != self.participation.meeting_id:
            raise ValidationError({"participation": "Игрок записан на другую встречу."})
        if self.participation.status in ["cancelled", "absent"]:
            raise ValidationError({"participation": "Игрок отменил запись или не пришёл."})
        if self.round.results.exclude(pk=self.pk).count() >= self.round.meeting.game.max_players:
            raise ValidationError({"round": "Достигнуто максимальное число игроков в партии."})
