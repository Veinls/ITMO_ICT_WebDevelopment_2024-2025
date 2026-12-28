from django.contrib.auth.models import AbstractUser
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateRangeField, RangeOperators
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Func, Q, Value


class Owner(AbstractUser):
    birth_date = models.DateField("Дата рождения", blank=True, null=True)
    passport_number = models.CharField("Номер паспорта", max_length=30, blank=True)
    home_address = models.CharField("Домашний адрес", max_length=255, blank=True)
    nationality = models.CharField("Национальность", max_length=100, blank=True)
    cars = models.ManyToManyField("Car", through="Ownership", related_name="owners")

    def __str__(self):
        return self.get_full_name() or self.username


class Car(models.Model):
    registration_number = models.CharField("Госномер", max_length=15, unique=True)
    brand = models.CharField("Марка", max_length=20)
    model = models.CharField("Модель", max_length=20)
    color = models.CharField("Цвет", max_length=30, blank=True)

    def __str__(self):
        return f"{self.brand} {self.model} ({self.registration_number})"


class Ownership(models.Model):
    owner = models.ForeignKey(Owner, on_delete=models.CASCADE, related_name="ownerships")
    car = models.ForeignKey(Car, on_delete=models.CASCADE, related_name="ownerships")
    start_date = models.DateField("Дата начала")
    end_date = models.DateField("Дата окончания", null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(end_date__gte=models.F("start_date")) | Q(end_date__isnull=True),
                name="ownership_dates_valid",
            ),
            ExclusionConstraint(
                name="ownership_no_overlapping_periods",
                expressions=[
                    ("car", RangeOperators.EQUAL),
                    (
                        Func(
                            F("start_date"),
                            F("end_date"),
                            Value("[]"),
                            function="DATERANGE",
                            output_field=DateRangeField(),
                        ),
                        RangeOperators.OVERLAPS,
                    ),
                ],
            ),
        ]

    def clean(self):
        if self.car_id and self.start_date:
            overlapping = Ownership.objects.filter(car_id=self.car_id).exclude(pk=self.pk)
            if self.end_date:
                overlapping = overlapping.filter(start_date__lte=self.end_date)
            overlapping = overlapping.filter(
                Q(end_date__isnull=True) | Q(end_date__gte=self.start_date)
            )
            if overlapping.exists():
                raise ValidationError("Периоды владения одним автомобилем не должны пересекаться.")

    def __str__(self):
        return f"{self.owner}: {self.car}"

    def save(self, *args, **kwargs):
        """Проверяет корректность периода на путях через ORM и админку."""
        self.full_clean()
        return super().save(*args, **kwargs)


class DrivingLicence(models.Model):
    owner = models.ForeignKey(Owner, on_delete=models.CASCADE, related_name="licences")
    number = models.CharField("Номер удостоверения", max_length=10)
    category = models.CharField("Тип", max_length=10)
    issue_date = models.DateField("Дата выдачи")

    def __str__(self):
        return f"{self.number} / {self.owner}"
