from django.contrib.auth import get_user_model
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.db import close_old_connections
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from .models import Agency, Country, Expedition, Reservation, Review
from .services import change_reservation_status, update_reservation


User = get_user_model()


class SiteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="climber", password="TestPassword123!")
        cls.other = User.objects.create_user(username="other", password="TestPassword123!")
        cls.staff = User.objects.create_superuser(username="admin", password="TestPassword123!")
        cls.country = Country.objects.create(name="Россия")
        agency = Agency.objects.create(name="Высота")
        cls.tour = Expedition.objects.create(
            title="Казбек",
            slug="kazbek",
            country=cls.country,
            agency=agency,
            description="Горный тур",
            start_date=timezone.localdate() + timedelta(days=30),
            end_date=timezone.localdate() + timedelta(days=37),
            price=1000,
            payment_terms="После подтверждения",
            group_capacity=2,
            difficulty=3,
        )

    def booking(self, user=None, participants=1):
        return Reservation.objects.create(
            user=user or self.user, expedition=self.tour, participants_count=participants
        )

    def test_registration_login(self):
        self.assertEqual(
            self.client.post(
                reverse("register"),
                {
                    "username": "newuser",
                    "password1": "TestPassword483!",
                    "password2": "TestPassword483!",
                },
            ).status_code,
            302,
        )
        self.client.logout()
        self.assertTrue(self.client.login(username="newuser", password="TestPassword483!"))

    def test_catalog_search_filter_and_pagination(self):
        self.assertContains(
            self.client.get(reverse("home"), {"q": "Казбек", "country": self.country.pk}), "Казбек"
        )
        self.assertNotContains(self.client.get(reverse("home"), {"q": "Несуществующий"}), "Казбек")
        for n in range(7):
            Expedition.objects.create(
                title=f"Казбек {n}",
                slug=f"kazbek-{n}",
                country=self.country,
                agency=self.tour.agency,
                description="тур",
                start_date=self.tour.start_date,
                end_date=self.tour.end_date,
                price=1000,
                payment_terms="оплата",
                group_capacity=2,
                difficulty=3,
            )
        response = self.client.get(reverse("home"), {"q": "Казбек", "country": self.country.pk})
        self.assertContains(response, "page=2")
        self.assertContains(response, f"country={self.country.pk}")

    def test_booking_create_duplicate_edit_delete(self):
        self.client.force_login(self.user)
        url = reverse("reserve", args=[self.tour.slug])
        data = {"participants_count": 1, "contact_phone": ""}
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(self.client.post(url, data).status_code, 200)
        item = Reservation.objects.get(user=self.user)
        self.assertEqual(
            self.client.post(
                reverse("reservation_edit", args=[item.pk]),
                {"participants_count": 2, "contact_phone": ""},
            ).status_code,
            302,
        )
        item.refresh_from_db()
        self.assertEqual(item.participants_count, 2)
        self.assertEqual(
            self.client.post(reverse("reservation_delete", args=[item.pk])).status_code, 302
        )
        self.assertFalse(Reservation.objects.filter(pk=item.pk).exists())

    def test_other_user_cannot_modify(self):
        item = self.booking()
        self.client.force_login(self.other)
        for name in (
            "reservation_edit",
            "reservation_delete",
            "reservation_cancel",
            "review_create",
        ):
            self.assertEqual(self.client.post(reverse(name, args=[item.pk])).status_code, 404)

    def test_invalid_participants_and_full_trip(self):
        self.client.force_login(self.user)
        url = reverse("reserve", args=[self.tour.slug])
        self.assertEqual(self.client.post(url, {"participants_count": 0}).status_code, 200)
        item = self.booking(self.other, 2)
        change_reservation_status(item.pk, Reservation.CONFIRMED, self.staff)
        self.assertEqual(self.client.post(url, {"participants_count": 1}).status_code, 200)
        self.assertFalse(Reservation.objects.filter(user=self.user).exists())

    def test_started_trip_not_bookable(self):
        self.tour.start_date = timezone.localdate()
        self.tour.save()
        self.client.force_login(self.user)
        self.assertEqual(
            self.client.post(
                reverse("reserve", args=[self.tour.slug]), {"participants_count": 1}
            ).status_code,
            403,
        )

    def test_staff_confirm_price_and_sales(self):
        item = self.booking()
        self.client.force_login(self.staff)
        self.assertEqual(
            self.client.post(reverse("management_confirm", args=[item.pk])).status_code, 302
        )
        item.refresh_from_db()
        self.assertEqual(item.status, Reservation.CONFIRMED)
        self.assertEqual(item.confirmed_unit_price, Decimal("1000"))
        self.tour.price = 3000
        self.tour.save()
        item.refresh_from_db()
        self.assertEqual(item.total_price, Decimal("1000"))
        response = self.client.get(reverse("sales"), {"country": self.country.pk})
        self.assertContains(response, "Казбек")
        self.assertContains(response, "climber")

    def test_admin_action_confirmation(self):
        item = self.booking()
        self.client.force_login(self.staff)
        response = self.client.post(
            reverse("admin:core_reservation_changelist"),
            {"action": "confirm_selected", "_selected_action": [str(item.pk)]},
        )
        self.assertEqual(response.status_code, 302)
        item.refresh_from_db()
        self.assertEqual(item.status, Reservation.CONFIRMED)

    def test_admin_stale_form_cannot_overwrite_status(self):
        item = self.booking()
        self.client.force_login(self.staff)
        change_reservation_status(item.pk, Reservation.CONFIRMED, self.staff)
        self.client.post(
            reverse("admin:core_reservation_change", args=[item.pk]), {"_save": "Save"}
        )
        item.refresh_from_db()
        self.assertEqual(item.status, Reservation.CONFIRMED)

    def test_user_cannot_access_or_confirm(self):
        item = self.booking()
        self.client.force_login(self.user)
        for name in ("management", "sales"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403)
        self.assertEqual(
            self.client.post(reverse("management_confirm", args=[item.pk])).status_code, 403
        )
        item.refresh_from_db()
        self.assertEqual(item.status, Reservation.PENDING)

    def test_confirmed_can_cancel_before_start(self):
        item = self.booking()
        change_reservation_status(item.pk, Reservation.CONFIRMED, self.staff)
        self.client.force_login(self.user)
        self.assertEqual(
            self.client.post(reverse("reservation_edit", args=[item.pk])).status_code, 403
        )
        self.assertEqual(
            self.client.post(reverse("reservation_delete", args=[item.pk])).status_code, 403
        )
        self.assertEqual(
            self.client.post(reverse("reservation_cancel", args=[item.pk])).status_code, 302
        )
        item.refresh_from_db()
        self.assertEqual(item.status, Reservation.CANCELLED)

    def test_review_only_after_completed_and_once(self):
        item = self.booking()
        change_reservation_status(item.pk, Reservation.CONFIRMED, self.staff)
        self.client.force_login(self.user)
        url = reverse("review_create", args=[item.pk])
        self.assertEqual(self.client.post(url, {"rating": 8, "text": "Хорошо"}).status_code, 403)
        self.tour.start_date = timezone.localdate() - timedelta(days=10)
        self.tour.end_date = timezone.localdate() - timedelta(days=1)
        Expedition.objects.filter(pk=self.tour.pk).update(
            start_date=self.tour.start_date, end_date=self.tour.end_date
        )
        self.assertEqual(self.client.post(url, {"rating": 11, "text": "Хорошо"}).status_code, 200)
        self.assertFalse(Review.objects.exists())
        self.assertEqual(self.client.post(url, {"rating": 8, "text": "Хорошо"}).status_code, 302)
        review = Review.objects.get()
        self.assertEqual(review.expedition_start_date, self.tour.start_date)
        self.assertEqual(self.client.post(url, {"rating": 8, "text": "Повтор"}).status_code, 403)
        self.assertContains(
            self.client.get(reverse("expedition_detail", args=[self.tour.slug])), "Хорошо"
        )

    def test_seed_twice_preserves_existing_user_password(self):
        from django.core.management import call_command

        user = User.objects.create_user(username="demo1", password="OriginalPassword123!")
        call_command("seed_demo", verbosity=0)
        count = Expedition.objects.count()
        call_command("seed_demo", verbosity=0)
        user.refresh_from_db()
        self.assertTrue(user.check_password("OriginalPassword123!"))
        self.assertEqual(Expedition.objects.count(), count)

    def test_guest_login_and_csrf_protect_reservation(self):
        url = reverse("reserve", args=[self.tour.slug])
        self.assertEqual(self.client.post(url, {"participants_count": 1}).status_code, 302)
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(url, {"participants_count": 1}).status_code, 403)
        self.assertFalse(Reservation.objects.exists())

    def test_sales_country_filter_and_pending_exclusion(self):
        other_country = Country.objects.create(name="Грузия")
        self.client.force_login(self.staff)
        pending = self.booking()
        self.assertNotContains(self.client.get(reverse("sales")), "climber")
        change_reservation_status(pending.pk, Reservation.CONFIRMED, self.staff)
        self.assertNotContains(
            self.client.get(reverse("sales"), {"country": other_country.pk}), "climber"
        )
        self.assertContains(
            self.client.get(reverse("sales"), {"country": self.country.pk}), "climber"
        )

    def test_csrf_and_post_required(self):
        item = self.booking()
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        url = reverse("management_confirm", args=[item.pk])
        self.assertEqual(client.get(url).status_code, 405)
        self.assertEqual(client.post(url).status_code, 403)
        item.refresh_from_db()
        self.assertEqual(item.status, Reservation.PENDING)

    def test_deleted_during_confirmation_is_handled(self):
        item = self.booking()
        self.client.force_login(self.staff)
        with patch("core.views.change_reservation_status", side_effect=Reservation.DoesNotExist):
            response = self.client.post(reverse("management_confirm", args=[item.pk]))
        self.assertEqual(response.status_code, 302)

    def test_started_pending_cannot_be_edited_or_deleted(self):
        item = self.booking()
        Expedition.objects.filter(pk=self.tour.pk).update(start_date=timezone.localdate())
        self.client.force_login(self.user)
        for name in ("reservation_edit", "reservation_delete", "reservation_cancel"):
            self.assertEqual(self.client.post(reverse(name, args=[item.pk])).status_code, 403)
        self.assertTrue(Reservation.objects.filter(pk=item.pk).exists())


class ConcurrencyTests(TransactionTestCase):
    def test_only_one_confirmation_for_last_place(self):
        country = Country.objects.create(name="Россия")
        agency = Agency.objects.create(name="Туры")
        tour = Expedition.objects.create(
            title="Тур",
            slug="tur",
            country=country,
            agency=agency,
            description="Тур",
            start_date=timezone.localdate() + timedelta(days=20),
            end_date=timezone.localdate() + timedelta(days=21),
            price=1000,
            payment_terms="Оплата",
            group_capacity=1,
            difficulty=1,
        )
        staff = User.objects.create_user(username="staff", is_staff=True)
        users = [User.objects.create_user(username=f"user{i}") for i in range(2)]
        items = [
            Reservation.objects.create(user=u, expedition=tour, participants_count=1) for u in users
        ]

        def confirm(pk):
            try:
                change_reservation_status(pk, Reservation.CONFIRMED, staff)
            except ValidationError:
                pass
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(confirm, [item.pk for item in items]))
        self.assertEqual(Reservation.objects.filter(status=Reservation.CONFIRMED).count(), 1)

    def test_edit_and_confirmation_do_not_overwrite_each_other(self):
        country = Country.objects.create(name="Россия")
        agency = Agency.objects.create(name="Туры")
        tour = Expedition.objects.create(
            title="Тур",
            slug="tour",
            country=country,
            agency=agency,
            description="Тур",
            start_date=timezone.localdate() + timedelta(days=20),
            end_date=timezone.localdate() + timedelta(days=21),
            price=1000,
            payment_terms="Оплата",
            group_capacity=2,
            difficulty=1,
        )
        staff = User.objects.create_user(username="staff", is_staff=True)
        user = User.objects.create_user(username="participant")
        item = Reservation.objects.create(user=user, expedition=tour, participants_count=1)

        def action(kind):
            try:
                if kind == "confirm":
                    change_reservation_status(item.pk, Reservation.CONFIRMED, staff)
                else:
                    update_reservation(
                        item.pk, user, {"participants_count": 2, "contact_phone": ""}
                    )
            except ValidationError:
                pass
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(action, ["confirm", "edit"]))
        item.refresh_from_db()
        self.assertEqual(item.status, Reservation.CONFIRMED)
        self.assertIn(item.participants_count, (1, 2))
        self.assertEqual(item.confirmed_unit_price, Decimal("1000"))
