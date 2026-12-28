from django.test import TestCase

from .exercises import create_data, run_queries
from .models import Car, DrivingLicence, Owner, Ownership


class Practice31Tests(TestCase):
    @classmethod
    def setUpTestData(cls):
        create_data()

    def test_seed_is_idempotent_and_assigns_each_owner(self):
        create_data()
        self.assertEqual(Owner.objects.count(), 7)
        self.assertEqual(Car.objects.count(), 6)
        self.assertEqual(DrivingLicence.objects.count(), 7)
        self.assertEqual(Ownership.objects.count(), 11)
        for owner in Owner.objects.all():
            self.assertTrue(1 <= owner.cars.count() <= 3)
            self.assertEqual(owner.licences.count(), 1)

    def test_all_five_filters(self):
        filters = run_queries()["filters"]
        self.assertEqual(len(filters), 5)
        self.assertEqual(len(filters["1_toyota"]), 2)
        self.assertEqual(len(filters["2_oleg"]), 2)
        self.assertEqual(len(filters["4_red_car_owners"]), 3)
        self.assertEqual(len(filters["5_ownership_started_2010"]), 1)
        licence = filters["3_licence_by_owner_id"]
        self.assertTrue(
            DrivingLicence.objects.filter(
                pk=licence["licence_id"], owner_id=licence["owner_id"]
            ).exists()
        )

    def test_all_five_aggregate_queries(self):
        queries = run_queries()["aggregates"]
        self.assertEqual(len(queries), 5)
        self.assertEqual(str(queries["1_oldest_licence"]["oldest_issue_date"]), "2005-03-15")
        self.assertEqual(str(queries["2_latest_camry_ownership"]["latest_start"]), "2022-01-01")
        self.assertEqual(str(queries["2_latest_camry_ownership"]["latest_end"]), "2023-01-01")
        self.assertEqual(
            sorted(row["car_count"] for row in queries["3_car_count_per_owner"]),
            [1, 1, 1, 1, 2, 2, 3],
        )
        self.assertEqual(
            {row["brand"]: row["car_count"] for row in queries["4_car_count_per_brand"]},
            {"Toyota": 2, "Lada": 2, "Honda": 1, "Kia": 1},
        )
        dates = [row["first_issue_date"] for row in queries["5_owners_by_licence_date"]]
        self.assertEqual(dates, sorted(dates))
        self.assertEqual(len(dates), 7)
