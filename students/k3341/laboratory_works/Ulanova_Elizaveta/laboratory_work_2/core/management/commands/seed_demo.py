from django.contrib.auth import get_user_model
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import Agency, Country, Expedition, Reservation, Review


User = get_user_model()


class Command(BaseCommand):
    help = "Добавляет примеры экспедиций и пользователей без изменения существующих данных."

    def handle(self, *args, **options):
        countries = [
            Country.objects.get_or_create(name=name)[0]
            for name in ("Россия", "Грузия", "Таджикистан", "Кыргызстан")
        ]
        agencies = [
            Agency.objects.get_or_create(name=name)[0] for name in ("Северный маршрут", "Высота")
        ]
        names = [
            "Ледники Безенги",
            "Восхождение на Казбек",
            "Перевалы Памира",
            "Кавказский маршрут",
            "Ала-Арча",
            "Фанские горы",
            "Долины Алтая",
            "Тянь-Шань",
            "Приэльбрусье",
            "Памирские озёра",
            "Казбек: подход",
            "Алтайские перевалы",
        ]
        today = timezone.localdate()
        tours = []
        for index, name in enumerate(names):
            start = today + timedelta(days=(-70 + index * 10) if index < 3 else (index * 14))
            tour, _ = Expedition.objects.get_or_create(
                slug=f"demo-tour-{index + 1}",
                defaults={
                    "title": name,
                    "country": countries[[0, 1, 2, 0, 3, 2, 0, 3, 0, 2, 1, 0][index]],
                    "agency": agencies[index % len(agencies)],
                    "description": "Горный маршрут в составе небольшой группы.",
                    "start_date": start,
                    "end_date": start + timedelta(days=7),
                    "price": Decimal(65000 + index * 5000),
                    "payment_terms": "Условия оплаты согласуются при подтверждении заявки.",
                    "group_capacity": 10,
                    "difficulty": index % 5 + 1,
                    "is_active": True,
                },
            )
            tours.append(tour)
        users = []
        for index in range(1, 4):
            user, created = User.objects.get_or_create(username=f"demo{index}")
            if created:
                user.set_password("DemoAscent2026!")
                user.save(update_fields=["password"])
            users.append(user)
        for index, tour in enumerate([tours[0], tours[1], tours[3], tours[4]]):
            user = users[index % len(users)]
            if Reservation.objects.filter(user=user, expedition=tour).exists():
                continue
            completed = tour.end_date < today
            reservation = Reservation.objects.create(
                user=user,
                expedition=tour,
                participants_count=1,
                status=Reservation.CONFIRMED if completed else Reservation.PENDING,
                confirmed_unit_price=tour.price if completed else None,
                confirmed_at=timezone.now() if completed else None,
            )
            if completed:
                Review.objects.create(
                    reservation=reservation,
                    rating=9,
                    text="Интересный маршрут и хорошая организация.",
                )
        self.stdout.write(self.style.SUCCESS("Примеры добавлены."))
