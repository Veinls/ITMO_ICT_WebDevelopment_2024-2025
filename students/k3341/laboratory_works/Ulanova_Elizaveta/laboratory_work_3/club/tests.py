from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import close_old_connections
from django.test import TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from .models import BoardGame, GameRound, Meeting, Participation, Player, RoundResult, Venue


class ClubAPITests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.host = User.objects.create_user("host", password="Boardgame!test42")
        self.other = User.objects.create_user("other", password="Boardgame!test42")
        self.admin = User.objects.create_user("admin", password="Boardgame!test42", is_staff=True)
        self.p1 = Player.objects.create(user=self.host)
        self.p2 = Player.objects.create(user=self.other)
        self.game = BoardGame.objects.create(
            title="Каркассон", min_players=2, max_players=5, duration_minutes=45
        )
        self.venue = Venue.objects.create(name="Клуб", address="Улица, 1", capacity=20)
        self.meeting = Meeting.objects.create(
            game=self.game,
            venue=self.venue,
            organizer=self.p1,
            title="Встреча",
            starts_at=timezone.now(),
            capacity=3,
        )
        self.client.force_authenticate(self.host)

    def test_registration_token_me_logout(self):
        self.client.force_authenticate(None)
        data = {
            "username": "newplayer",
            "password": "Complex!password42",
            "re_password": "Complex!password42",
        }
        self.assertEqual(self.client.post("/api/auth/users/", data).status_code, 201)
        response = self.client.post(
            "/api/auth/token/login/", {"username": data["username"], "password": data["password"]}
        )
        self.assertEqual(response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + response.data["auth_token"])
        self.assertEqual(self.client.get("/api/auth/users/me/").data["username"], "newplayer")
        self.assertEqual(self.client.post("/api/auth/token/logout/").status_code, 204)
        self.assertEqual(self.client.get("/api/meetings/").status_code, 401)

    def test_profile_created_once_and_owner_only(self):
        self.assertEqual(self.client.post("/api/players/", {}).status_code, 400)
        self.assertEqual(
            self.client.patch(f"/api/players/{self.p2.pk}/", {"bio": "change"}).status_code, 403
        )
        self.assertEqual(
            self.client.patch(f"/api/players/{self.p1.pk}/", {"bio": "Люблю игры"}).status_code, 200
        )

    def test_catalog_crud_and_invalid_limits(self):
        self.assertEqual(self.client.post("/api/venues/", {}).status_code, 403)
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            "/api/games/",
            {"title": "Игра", "min_players": 4, "max_players": 2, "duration_minutes": 30},
        )
        self.assertEqual(response.status_code, 400)
        response = self.client.post(
            "/api/venues/", {"name": "Тест", "address": "Улица, 2", "capacity": 10}
        )
        self.assertEqual(response.status_code, 201)
        url = f"/api/venues/{response.data['id']}/"
        self.assertEqual(self.client.patch(url, {"capacity": 12}).status_code, 200)
        self.assertEqual(self.client.delete(url).status_code, 204)

    def test_meeting_owner_and_venue_capacity(self):
        data = {
            "game": self.game.pk,
            "venue": self.venue.pk,
            "title": "Новая",
            "starts_at": timezone.now().isoformat(),
            "capacity": 21,
        }
        self.assertEqual(self.client.post("/api/meetings/", data).status_code, 400)
        data["capacity"] = 4
        response = self.client.post("/api/meetings/", data)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["organizer"], self.p1.pk)
        self.client.force_authenticate(self.other)
        self.assertEqual(
            self.client.patch(f"/api/meetings/{self.meeting.pk}/", {"title": "чужая"}).status_code,
            403,
        )

    def test_duplicate_registration_and_last_seat(self):
        self.meeting.capacity = 1
        self.meeting.save()
        self.assertEqual(
            self.client.post("/api/participations/", {"meeting": self.meeting.pk}).status_code, 201
        )
        self.assertEqual(
            self.client.post("/api/participations/", {"meeting": self.meeting.pk}).status_code, 400
        )
        self.client.force_authenticate(self.other)
        self.assertEqual(
            self.client.post("/api/participations/", {"meeting": self.meeting.pk}).status_code, 400
        )

    def test_cancellation_releases_place_and_attendance_permission(self):
        entry = Participation.objects.create(meeting=self.meeting, player=self.p2)
        self.client.force_authenticate(self.other)
        url = f"/api/participations/{entry.pk}/"
        self.assertEqual(self.client.patch(url, {"status": "attended"}).status_code, 400)
        self.assertEqual(self.client.patch(url, {"status": "cancelled"}).status_code, 200)
        self.client.force_authenticate(self.host)
        self.assertEqual(self.client.patch(url, {"status": "attended"}).status_code, 200)

    def test_nested_relations(self):
        Participation.objects.create(meeting=self.meeting, player=self.p2)
        GameRound.objects.create(meeting=self.meeting, number=1)
        response = self.client.get(f"/api/meetings/{self.meeting.pk}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["rounds"][0]["number"], 1)
        self.assertEqual(response.data["players"][0]["username"], "other")
        self.assertNotIn("preferred_contact", response.data["players"][0])

    def test_result_must_belong_to_same_meeting(self):
        entry = Participation.objects.create(meeting=self.meeting, player=self.p1)
        different = Meeting.objects.create(
            game=self.game,
            venue=self.venue,
            organizer=self.p1,
            title="Другая",
            starts_at=timezone.now(),
            capacity=3,
        )
        rnd = GameRound.objects.create(meeting=different, number=1)
        self.assertEqual(
            self.client.post(
                "/api/results/", {"round": rnd.pk, "participation": entry.pk}
            ).status_code,
            400,
        )

    def test_round_complete_validation_and_result_crud(self):
        rnd = GameRound.objects.create(meeting=self.meeting, number=1)
        url = f"/api/rounds/{rnd.pk}/"
        now = timezone.now()
        data = {
            "status": "completed",
            "started_at": now.isoformat(),
            "finished_at": (now + timedelta(minutes=45)).isoformat(),
        }
        self.assertEqual(self.client.patch(url, data).status_code, 400)
        for place, player in enumerate([self.p1, self.p2], 1):
            entry = Participation.objects.create(meeting=self.meeting, player=player)
            result = self.client.post(
                "/api/results/",
                {"round": rnd.pk, "participation": entry.pk, "place": place, "points": 100 - place},
            )
            self.assertEqual(result.status_code, 201, result.data)
        self.assertEqual(self.client.patch(url, data).status_code, 200)
        result_url = f"/api/results/{result.data['id']}/"
        self.assertEqual(self.client.patch(result_url, {"points": 20}).status_code, 400)
        self.assertEqual(self.client.delete(result_url).status_code, 400)
        self.assertEqual(self.client.patch(url, {"status": "active"}).status_code, 200)
        self.assertEqual(self.client.delete(result_url).status_code, 204)

    def test_protected_delete(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.delete(f"/api/games/{self.game.pk}/").status_code, 409)

    def test_analytics_counts_do_not_multiply(self):
        for player in [self.p1, self.p2]:
            entry = Participation.objects.create(
                meeting=self.meeting, player=player, status="attended"
            )
            for n in [1, 2]:
                rnd, _ = GameRound.objects.get_or_create(
                    meeting=self.meeting, number=n, defaults={"status": "completed"}
                )
                RoundResult.objects.create(
                    round=rnd, participation=entry, place=1 if player == self.p1 else 2
                )
        response = self.client.get("/api/analytics/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["popular_games"][0]["registrations"], 2)
        self.assertEqual(response.data["leaderboard"][0]["wins"], 2)
        self.assertAlmostEqual(response.data["meeting_occupancy"][0]["occupancy_percent"], 200 / 3)

    def test_participants_exclude_only_cancelled_registration(self):
        Participation.objects.create(meeting=self.meeting, player=self.p2)
        different = Meeting.objects.create(
            game=self.game,
            venue=self.venue,
            organizer=self.p1,
            title="Другая",
            starts_at=timezone.now(),
            capacity=3,
        )
        Participation.objects.create(meeting=different, player=self.p2, status="cancelled")
        response = self.client.get(f"/api/meetings/{self.meeting.pk}/participants/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["id"] for item in response.data], [self.p2.pk])

    def test_deletion_of_meeting_with_results_is_protected(self):
        entry = Participation.objects.create(meeting=self.meeting, player=self.p1)
        rnd = GameRound.objects.create(meeting=self.meeting, number=1)
        RoundResult.objects.create(round=rnd, participation=entry, place=1)
        response = self.client.delete(f"/api/meetings/{self.meeting.pk}/")
        self.assertEqual(response.status_code, 409)
        self.assertTrue(Meeting.objects.filter(pk=self.meeting.pk).exists())

    def test_validation_does_not_mutate_existing_instance(self):
        from .serializers import VenueSerializer

        serializer = VenueSerializer(self.venue, data={"capacity": 0}, partial=True)
        self.assertFalse(serializer.is_valid())
        self.assertEqual(self.venue.capacity, 20)

    def test_player_cannot_erase_recorded_attendance(self):
        entry = Participation.objects.create(
            meeting=self.meeting, player=self.p2, status="attended"
        )
        self.client.force_authenticate(self.other)
        response = self.client.patch(f"/api/participations/{entry.pk}/", {"status": "registered"})
        self.assertEqual(response.status_code, 400)
        entry.refresh_from_db()
        self.assertEqual(entry.status, "attended")

    def test_player_cannot_cancel_after_start_but_organizer_can(self):
        entry = Participation.objects.create(meeting=self.meeting, player=self.p2)
        self.meeting.status = "active"
        self.meeting.save()
        url = f"/api/participations/{entry.pk}/"
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.patch(url, {"status": "cancelled"}).status_code, 400)
        self.client.force_authenticate(self.host)
        self.assertEqual(self.client.patch(url, {"status": "cancelled"}).status_code, 200)

    def test_invalid_filters_return_validation_error(self):
        for query in ["game=²", "game=-1", "venue=9999999999999999999999999", "status=typo"]:
            with self.subTest(query=query):
                self.assertEqual(self.client.get("/api/meetings/?" + query).status_code, 400)
        self.assertEqual(self.client.get(f"/api/meetings/?game={self.game.pk}").status_code, 200)

    def test_cancelled_round_results_cannot_be_deleted(self):
        entry = Participation.objects.create(meeting=self.meeting, player=self.p1)
        rnd = GameRound.objects.create(meeting=self.meeting, number=1, status="cancelled")
        result = RoundResult.objects.create(round=rnd, participation=entry, place=1)
        self.assertEqual(self.client.delete(f"/api/results/{result.pk}/").status_code, 400)

    def test_round_number_and_time_constraints(self):
        now = timezone.now()
        response = self.client.post(
            "/api/rounds/",
            {
                "meeting": self.meeting.pk,
                "number": 1,
                "started_at": now.isoformat(),
                "finished_at": (now - timedelta(minutes=1)).isoformat(),
            },
        )
        self.assertEqual(response.status_code, 400)
        GameRound.objects.create(meeting=self.meeting, number=1)
        self.assertEqual(
            self.client.post("/api/rounds/", {"meeting": self.meeting.pk, "number": 1}).status_code,
            400,
        )


class ConcurrentRegistrationTests(TransactionTestCase):
    def test_only_one_request_gets_last_seat(self):
        users = [get_user_model().objects.create_user(f"racer{i}") for i in range(2)]
        players = [Player.objects.create(user=u) for u in users]
        venue = Venue.objects.create(name="Клуб", address="Адрес", capacity=10)
        game = BoardGame.objects.create(
            title="Игра", min_players=1, max_players=4, duration_minutes=10
        )
        meeting = Meeting.objects.create(
            game=game,
            venue=venue,
            organizer=players[0],
            title="Последнее место",
            starts_at=timezone.now(),
            capacity=1,
        )

        def register(user):
            close_old_connections()
            try:
                client = APIClient()
                client.force_authenticate(user)
                return client.post("/api/participations/", {"meeting": meeting.pk}).status_code
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = sorted(pool.map(register, users))
        self.assertEqual(statuses, [201, 400])
        self.assertEqual(meeting.participations.count(), 1)
