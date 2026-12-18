from datetime import date

from django.core.management.base import BaseCommand

from project_first_app.models import Car, DrivingLicence, Owner, Ownership


class Command(BaseCommand):
    help = "Добавляет вымышленные данные для практических работ."

    def handle(self, *args, **options) -> None:
        owners = []
        cars = []
        for number in range(1, 7):
            owner, created = Owner.objects.get_or_create(
                username=f"practice_owner_{number}",
                defaults={
                    "first_name": f"Владелец {number}",
                    "last_name": "Учебный",
                    "birth_date": date(1990, 1, number),
                    "passport_number": f"DEMO{number:06}",
                    "home_address": "Учебный адрес",
                    "nationality": "Учебные данные",
                },
            )
            if created:
                owner.set_password("PracticeOnly2026!")
                owner.save(update_fields=["password"])
            DrivingLicence.objects.get_or_create(
                owner=owner,
                number=f"TEST{number:06}",
                defaults={
                    "category": "B",
                    "issue_date": date(2015, 1, 1),
                },
            )
            car, _ = Car.objects.get_or_create(
                registration_number=f"TEST{number:04}",
                defaults={
                    "brand": "Учебная",
                    "model": f"Модель {number}",
                    "color": "синий",
                },
            )
            owners.append(owner)
            cars.append(car)
        for index in range(4):
            for owner_index in range(2):
                start = date(2018 + owner_index * 3, 1, 1)
                end = date(2020 + owner_index * 3, 1, 1)
                Ownership.objects.get_or_create(
                    car=cars[index],
                    owner=owners[owner_index],
                    start_date=start,
                    defaults={"end_date": end},
                )
        self.stdout.write(self.style.SUCCESS("Вымышленные владельцы и автомобили готовы."))
