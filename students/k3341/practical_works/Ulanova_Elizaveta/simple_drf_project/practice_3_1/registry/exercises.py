"""Практика 3.1: данные и десять запросов по модели из практики 2.1."""

from datetime import date
from secrets import choice

from django.db import transaction
from django.db.models import Count, Max, Min

from .models import Car, DrivingLicence, Owner, Ownership


@transaction.atomic
def create_data():
    owner_names = [
        ("Олег", "Иванов"),
        ("Анна", "Петрова"),
        ("Иван", "Сидоров"),
        ("Мария", "Смирнова"),
        ("Олег", "Волков"),
        ("Елена", "Орлова"),
        ("Павел", "Морозов"),
    ]
    car_data = [
        ("Toyota", "Camry", "красный"),
        ("Toyota", "Corolla", "синий"),
        ("Lada", "Vesta", "красный"),
        ("Kia", "Rio", "белый"),
        ("Honda", "Civic", "чёрный"),
        ("Lada", "Granta", "серый"),
    ]
    owners, cars = [], []
    for i, (first, last) in enumerate(owner_names):
        owner, created = Owner.objects.get_or_create(
            username=f"p31_owner_{i + 1}",
            defaults={"first_name": first, "last_name": last, "birth_date": date(1985 + i, 1, 10)},
        )
        if created:
            owner.set_unusable_password()
            owner.save(update_fields=["password"])
        DrivingLicence.objects.get_or_create(
            owner=owner,
            number=f"P31{i + 1:07}",
            defaults={"category": "B", "issue_date": date(2005 + i, 3, 15)},
        )
        owners.append(owner)
    for i, (brand, model, color) in enumerate(car_data):
        car, _ = Car.objects.get_or_create(
            registration_number=f"P31-{i + 1:03}",
            defaults={"brand": brand, "model": model, "color": color},
        )
        cars.append(car)
    # Исторические периоды не пересекаются даже при повторном использовании машины.
    assignment = [(0, 1), (1,), (2, 3), (3,), (4,), (5,), (0, 2, 5)]
    for i, indexes in enumerate(assignment):
        for index in indexes:
            Ownership.objects.get_or_create(
                owner=owners[i],
                car=cars[index],
                start_date=date(2010 + 2 * i, 1, 1),
                defaults={"end_date": date(2011 + 2 * i, 1, 1)},
            )
    return owners, cars


def run_queries():
    owners = Owner.objects.filter(username__startswith="p31_owner_")
    cars = Car.objects.filter(registration_number__startswith="P31-")
    ownerships = Ownership.objects.filter(owner__in=owners, car__in=cars)
    random_owner = choice(list(owners))
    # По id случайного владельца получаем именно экземпляр модели удостоверения.
    licence = DrivingLicence.objects.get(owner_id=random_owner.pk)
    filters = {
        "1_toyota": list(cars.filter(brand="Toyota").values("id", "brand", "model")),
        "2_oleg": list(owners.filter(first_name="Олег").values("id", "first_name", "last_name")),
        "3_licence_by_owner_id": {
            "owner_id": random_owner.pk,
            "licence_id": licence.pk,
            "number": licence.number,
            "issue_date": licence.issue_date,
        },
        "4_red_car_owners": list(
            owners.filter(ownerships__car__color="красный")
            .distinct()
            .values("id", "first_name", "last_name")
        ),
        "5_ownership_started_2010": list(
            owners.filter(ownerships__start_date__year=2010)
            .distinct()
            .values("id", "first_name", "last_name")
        ),
    }
    aggregates = {
        "1_oldest_licence": DrivingLicence.objects.filter(owner__in=owners).aggregate(
            oldest_issue_date=Min("issue_date")
        ),
        "2_latest_camry_ownership": ownerships.filter(car__model="Camry").aggregate(
            latest_start=Max("start_date"), latest_end=Max("end_date")
        ),
        "3_car_count_per_owner": list(
            owners.annotate(car_count=Count("cars", distinct=True))
            .order_by("id")
            .values("id", "first_name", "last_name", "car_count")
        ),
        "4_car_count_per_brand": list(
            cars.values("brand").annotate(car_count=Count("id")).order_by("brand")
        ),
        # Min + distinct сохраняют одного владельца даже при нескольких удостоверениях.
        "5_owners_by_licence_date": list(
            owners.annotate(first_issue_date=Min("licences__issue_date"))
            .order_by("first_issue_date", "id")
            .distinct()
            .values("id", "first_name", "last_name", "first_issue_date")
        ),
    }
    return {
        "created_owners": list(owners.order_by("id").values("id", "first_name", "last_name")),
        "created_cars": list(cars.order_by("id").values("id", "brand", "model", "color")),
        "licences": list(
            DrivingLicence.objects.filter(owner__in=owners)
            .order_by("owner_id")
            .values("owner_id", "number", "issue_date")
        ),
        "ownerships": list(
            ownerships.order_by("owner_id", "car_id").values(
                "owner_id", "car_id", "start_date", "end_date"
            )
        ),
        "filters": filters,
        "aggregates": aggregates,
    }
