from datetime import date

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Car, Owner, Ownership


class PracticeTests(TestCase):
    def setUp(self):
        self.owner = Owner.objects.create_user(username="owner", password="test-pass-123")
        self.car = Car.objects.create(registration_number="A123AA", brand="Lada", model="Niva")

    def test_owner_and_car_pages(self):
        for url in [
            "/",
            f"/owner/{self.owner.pk}/",
            "/cars/",
            f"/cars/{self.car.pk}/",
            "/owner/new/",
            "/cars/new/",
        ]:
            self.assertEqual(self.client.get(url).status_code, 200)

    def test_ownership_periods_do_not_overlap(self):
        Ownership.objects.create(
            owner=self.owner, car=self.car, start_date=date(2020, 1, 1), end_date=date(2021, 1, 1)
        )
        item = Ownership(
            owner=self.owner, car=self.car, start_date=date(2020, 12, 1), end_date=date(2022, 1, 1)
        )
        with self.assertRaises(ValidationError):
            item.full_clean()
        with self.assertRaises(ValidationError):
            item.save()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Ownership.objects.bulk_create([item])

    def test_owner_form_stores_extra_fields(self):
        response = self.client.post(
            reverse("owner_create"),
            {
                "username": "new_owner",
                "password1": "TestPassword483!",
                "password2": "TestPassword483!",
                "first_name": "Тест",
                "last_name": "Пример",
                "birth_date": "1990-01-01",
                "passport_number": "TEST000001",
                "home_address": "Учебный адрес",
                "nationality": "Учебная",
            },
        )
        self.assertEqual(response.status_code, 302)
        owner = Owner.objects.get(username="new_owner")
        self.assertEqual(owner.passport_number, "TEST000001")
        self.assertEqual(owner.home_address, "Учебный адрес")

    def test_car_create_edit_delete(self):
        data = {"registration_number": "B123BB", "brand": "Volvo", "model": "V40", "color": "white"}
        self.assertEqual(self.client.post(reverse("car_create"), data).status_code, 302)
        car = Car.objects.get(registration_number="B123BB")
        data["color"] = "blue"
        self.assertEqual(
            self.client.post(reverse("car_edit", args=[car.pk]), data).status_code, 302
        )
        self.assertEqual(self.client.post(reverse("car_delete", args=[car.pk])).status_code, 302)
