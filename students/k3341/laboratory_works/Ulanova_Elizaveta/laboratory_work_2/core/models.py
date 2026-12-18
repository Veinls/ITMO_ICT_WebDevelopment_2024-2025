from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q, Sum
from django.utils import timezone


class Country(models.Model):
    name = models.CharField("Страна", max_length=100, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Страны"

    def __str__(self):
        return self.name


class Agency(models.Model):
    name = models.CharField("Название", max_length=120)

    class Meta:
        verbose_name_plural = "Агентства"

    def __str__(self):
        return self.name


class Expedition(models.Model):
    DIFFICULTY = [
        (1, "Базовая"),
        (2, "Продвинутая"),
        (3, "Техническая"),
        (4, "Высокая"),
        (5, "Экстремальная"),
    ]
    title = models.CharField("Название", max_length=180)
    slug = models.SlugField(unique=True)
    country = models.ForeignKey(Country, on_delete=models.PROTECT, related_name="expeditions")
    agency = models.ForeignKey(Agency, on_delete=models.PROTECT, related_name="expeditions")
    description = models.TextField("Описание")
    start_date = models.DateField("Начало")
    end_date = models.DateField("Окончание")
    price = models.DecimalField(
        "Цена", max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0"))]
    )
    payment_terms = models.TextField("Условия оплаты")
    group_capacity = models.PositiveSmallIntegerField(
        "Вместимость", validators=[MinValueValidator(1)]
    )
    difficulty = models.PositiveSmallIntegerField("Сложность", choices=DIFFICULTY)
    is_active = models.BooleanField("Доступен", default=True)

    class Meta:
        ordering = ["start_date", "pk"]
        constraints = [
            models.CheckConstraint(
                condition=Q(end_date__gte=models.F("start_date")), name="expedition_dates_valid"
            ),
            models.CheckConstraint(
                condition=Q(group_capacity__gte=1), name="expedition_capacity_positive"
            ),
            models.CheckConstraint(condition=Q(price__gte=0), name="expedition_price_nonnegative"),
            models.CheckConstraint(
                condition=Q(difficulty__gte=1, difficulty__lte=5),
                name="expedition_difficulty_valid",
            ),
        ]

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        if self.pk:
            count = (
                self.reservations.filter(status=Reservation.CONFIRMED).aggregate(
                    total=Sum("participants_count")
                )["total"]
                or 0
            )
            old = Expedition.objects.get(pk=self.pk)
            if self.group_capacity is not None and self.group_capacity < count:
                raise ValidationError(
                    {"group_capacity": "Вместимость меньше числа подтверждённых участников."}
                )
            if count and (self.start_date != old.start_date or self.end_date != old.end_date):
                raise ValidationError("Нельзя изменять даты тура с подтверждёнными заявками.")

    @property
    def available_places(self):
        count = getattr(self, "confirmed_participants", None)
        if count is None:
            count = (
                self.reservations.filter(status=Reservation.CONFIRMED).aggregate(
                    total=Sum("participants_count")
                )["total"]
                or 0
            )
        return max(0, self.group_capacity - count)


class Reservation(models.Model):
    PENDING, CONFIRMED, CANCELLED = "pending", "confirmed", "cancelled"
    STATUSES = [
        (PENDING, "Ожидает подтверждения"),
        (CONFIRMED, "Подтверждена"),
        (CANCELLED, "Отменена"),
    ]
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="reservations"
    )
    expedition = models.ForeignKey(
        Expedition, on_delete=models.PROTECT, related_name="reservations"
    )
    participants_count = models.PositiveSmallIntegerField(
        "Участников", default=1, validators=[MinValueValidator(1)]
    )
    contact_phone = models.CharField("Телефон", max_length=30, blank=True)
    status = models.CharField(max_length=12, choices=STATUSES, default=PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    confirmed_unit_price = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="confirmed_reservations",
    )

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "expedition"],
                condition=Q(status__in=["pending", "confirmed"]),
                name="one_active_reservation_per_user",
            ),
            models.CheckConstraint(
                condition=Q(participants_count__gte=1), name="reservation_participants_positive"
            ),
        ]

    def __str__(self):
        return f"{self.user} — {self.expedition}"

    @property
    def total_price(self):
        price = (
            self.confirmed_unit_price
            if self.confirmed_unit_price is not None
            else self.expedition.price
        )
        return price * self.participants_count


class Review(models.Model):
    reservation = models.OneToOneField(Reservation, on_delete=models.PROTECT, related_name="review")
    expedition_start_date = models.DateField()
    expedition_end_date = models.DateField()
    rating = models.PositiveSmallIntegerField(
        "Оценка", validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    text = models.TextField("Отзыв")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(rating__gte=1, rating__lte=10), name="review_rating_range"
            )
        ]

    def clean(self):
        if self.reservation_id:
            reservation = self.reservation
            if (
                reservation.status != Reservation.CONFIRMED
                or reservation.expedition.end_date >= timezone.localdate()
            ):
                raise ValidationError("Отзыв доступен после завершения подтверждённого тура.")

    def save(self, *args, **kwargs):
        if self.reservation_id and not self.pk:
            self.expedition_start_date = self.reservation.expedition.start_date
            self.expedition_end_date = self.reservation.expedition.end_date
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reservation.user} — {self.rating}/10"
