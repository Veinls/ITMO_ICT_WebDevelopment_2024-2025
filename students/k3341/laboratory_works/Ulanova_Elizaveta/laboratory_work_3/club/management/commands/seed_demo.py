from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from club.models import BoardGame, GameRound, Meeting, Participation, Player, RoundResult, Venue


class Command(BaseCommand):
    help = "Создать демонстрационные данные без удаления существующих записей."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password", required=True, help="Пароль только для новых демонстрационных аккаунтов"
        )

    @transaction.atomic
    def handle(self, *args, **options):
        players = []
        for username, staff in [("club_admin", True), ("alice", False), ("boris", False)]:
            user, created = get_user_model().objects.get_or_create(
                username=username, defaults={"is_staff": staff, "is_superuser": staff}
            )
            if created:
                user.set_password(options["password"])
                user.save()
            profile, _ = Player.objects.get_or_create(user=user)
            players.append(profile)
        game, _ = BoardGame.objects.get_or_create(
            title="Каркассон",
            defaults={
                "description": "Размещайте тайлы и собирайте очки.",
                "min_players": 2,
                "max_players": 5,
                "duration_minutes": 45,
                "min_age": 7,
            },
        )
        chess, _ = BoardGame.objects.get_or_create(
            title="Шахматы",
            defaults={
                "description": "Классическая стратегическая игра для двух игроков.",
                "min_players": 2,
                "max_players": 2,
                "duration_minutes": 60,
                "min_age": 6,
            },
        )
        venue, _ = Venue.objects.get_or_create(
            name="Клуб «Свой ход»",
            defaults={"address": "Санкт-Петербург, Учебная улица, 10", "capacity": 30},
        )
        Meeting.objects.get_or_create(
            title="Шахматный вечер — демо",
            organizer=players[0],
            defaults={
                "approval_status": "approved",
                "game": chess,
                "venue": venue,
                "starts_at": timezone.now() + timedelta(days=7),
                "capacity": 2,
                "description": "Встреча для дружеской партии в шахматы.",
            },
        )
        meeting, _ = Meeting.objects.get_or_create(
            title="Вечер Каркассона — демо",
            organizer=players[0],
            defaults={
                "approval_status": "approved",
                "game": game,
                "venue": venue,
                "starts_at": timezone.now() + timedelta(days=2),
                "capacity": 5,
            },
        )
        for player in players:
            Participation.objects.get_or_create(meeting=meeting, player=player)
        played, _ = Meeting.objects.get_or_create(
            title="Каркассон: завершённая встреча — демо",
            organizer=players[0],
            defaults={
                "approval_status": "approved",
                "game": game,
                "venue": venue,
                "starts_at": timezone.now() - timedelta(days=1),
                "capacity": 5,
                "status": "completed",
            },
        )
        rnd, _ = GameRound.objects.get_or_create(
            meeting=played,
            number=1,
            defaults={
                "started_at": played.starts_at,
                "finished_at": played.starts_at + timedelta(minutes=45),
                "status": "completed",
            },
        )
        for place, player in enumerate(players[1:], start=1):
            entry, _ = Participation.objects.get_or_create(
                meeting=played, player=player, defaults={"status": "attended"}
            )
            RoundResult.objects.get_or_create(
                round=rnd,
                participation=entry,
                defaults={"points": 100 - place * 10, "place": place},
            )
        self.stdout.write(
            self.style.SUCCESS(
                "Готово: club_admin, alice, boris. Пароли существующих аккаунтов не изменены."
            )
        )
