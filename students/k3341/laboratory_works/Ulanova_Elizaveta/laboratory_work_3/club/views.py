from django.db import connection, transaction
from django.db.models import Count, F, FloatField, Q, Value
from django.db.models.functions import Cast, NullIf
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import permissions, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import BoardGame, GameRound, Meeting, Participation, Player, RoundResult, Venue
from .serializers import (
    GameSerializer,
    MeetingDetailSerializer,
    MeetingSerializer,
    ParticipationSerializer,
    PlayerSerializer,
    PublicPlayerSerializer,
    ResultSerializer,
    RoundSerializer,
    VenueSerializer,
)


class SafeWritesMixin:
    """Одна транзакционная блокировка для согласованных записей учебного API.

    Все изменения API проходят через неё, включая проверки сериализаторов.
    Это предотвращает две одновременные записи на последнее место.
    """

    def lock(self):
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(%s)", [334103])

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        self.lock()
        return super().create(request, *args, **kwargs)

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        self.lock()
        return super().update(request, *args, **kwargs)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        self.lock()
        return super().destroy(request, *args, **kwargs)


class CatalogPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (
            request.method in permissions.SAFE_METHODS or request.user.is_staff
        )


class BaseViewSet(SafeWritesMixin, viewsets.ModelViewSet):
    pass


class GameViewSet(BaseViewSet):
    queryset = BoardGame.objects.order_by("id")
    serializer_class = GameSerializer
    permission_classes = [CatalogPermission]

    def perform_update(self, serializer):
        game = serializer.instance
        if GameRound.objects.filter(meeting__game=game).exists():
            old = BoardGame.objects.get(pk=game.pk)
            if any(
                serializer.validated_data.get(k, getattr(old, k)) != getattr(old, k)
                for k in ["min_players", "max_players"]
            ):
                raise ValidationError("Нельзя менять лимиты игры, для которой уже есть партии.")
        serializer.save()


class VenueViewSet(BaseViewSet):
    queryset = Venue.objects.order_by("id")
    serializer_class = VenueSerializer
    permission_classes = [CatalogPermission]


class PlayerViewSet(BaseViewSet):
    queryset = Player.objects.select_related("user").order_by("id")
    serializer_class = PlayerSerializer

    def get_serializer_class(self):
        if (
            self.action == "retrieve"
            and self.request.user.is_authenticated
            and hasattr(self.request.user, "player")
            and str(self.request.user.player.pk) == str(self.kwargs.get("pk"))
        ):
            return PlayerSerializer
        if self.action in ["list", "retrieve"]:
            return PublicPlayerSerializer
        return PlayerSerializer

    def get_object(self):
        obj = super().get_object()
        if self.request.method not in permissions.SAFE_METHODS and not (
            obj.user_id == self.request.user.id or self.request.user.is_staff
        ):
            raise PermissionDenied("Можно изменять только свой профиль.")
        return obj


class MeetingViewSet(BaseViewSet):
    queryset = (
        Meeting.objects.select_related("game", "venue", "organizer__user")
        .prefetch_related("players__user", "participations__player__user", "rounds__results")
        .order_by("starts_at", "id")
    )
    serializer_class = MeetingSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        if not self.request.user.is_staff:
            qs = qs.filter(Q(approval_status="approved") | Q(organizer__user=self.request.user))
        for field in ["game", "venue", "status"]:
            value = self.request.query_params.get(field)
            if value:
                validator = (
                    serializers.ChoiceField(choices=Meeting.Status.choices)
                    if field == "status"
                    else serializers.IntegerField(min_value=1, max_value=2**63 - 1)
                )
                try:
                    value = validator.run_validation(value)
                except ValidationError as exc:
                    raise ValidationError({field: exc.detail}) from exc
                qs = qs.filter(**{field: value})
        return qs

    def get_serializer_class(self):
        return MeetingDetailSerializer if self.action == "retrieve" else MeetingSerializer

    def get_object(self):
        obj = super().get_object()
        if self.request.method not in permissions.SAFE_METHODS:
            require_organizer(self.request.user, obj)
        return obj

    @extend_schema(responses=PublicPlayerSerializer(many=True))
    @action(detail=True, methods=["get"], pagination_class=None)
    def participants(self, request, pk=None):
        meeting = self.get_object()
        qs = (
            Player.objects.filter(
                participations__meeting=meeting,
                participations__status__in=["registered", "attended", "absent"],
            )
            .select_related("user")
            .order_by("id")
        )
        return Response(PublicPlayerSerializer(qs, many=True).data)


class ParticipationViewSet(BaseViewSet):
    queryset = Participation.objects.select_related("player__user", "meeting__organizer").order_by(
        "id"
    )
    serializer_class = ParticipationSerializer

    def get_object(self):
        obj = super().get_object()
        user = self.request.user
        if self.request.method not in permissions.SAFE_METHODS and not (
            user.is_staff
            or obj.player.user_id == user.id
            or obj.meeting.organizer.user_id == user.id
        ):
            raise PermissionDenied("Управлять записью могут участник и организатор.")
        return obj

    def perform_destroy(self, instance):
        if instance.meeting.status != "planned" and not (
            self.request.user.is_staff or instance.meeting.organizer.user_id == self.request.user.id
        ):
            raise PermissionDenied("После начала встречи запись удаляет организатор.")
        instance.delete()


def require_organizer(user, meeting):
    if not (user.is_staff or meeting.organizer.user_id == user.id):
        raise PermissionDenied("Изменения доступны организатору встречи.")


class RoundViewSet(BaseViewSet):
    queryset = GameRound.objects.select_related("meeting__organizer").order_by(
        "meeting_id", "number"
    )
    serializer_class = RoundSerializer

    def get_object(self):
        obj = super().get_object()
        if self.request.method not in permissions.SAFE_METHODS:
            require_organizer(self.request.user, obj.meeting)
        return obj

    def perform_create(self, serializer):
        require_organizer(self.request.user, serializer.validated_data["meeting"])
        serializer.save()


class ResultViewSet(BaseViewSet):
    queryset = RoundResult.objects.select_related(
        "round__meeting__organizer", "participation"
    ).order_by("id")
    serializer_class = ResultSerializer

    def get_object(self):
        obj = super().get_object()
        if self.request.method not in permissions.SAFE_METHODS:
            require_organizer(self.request.user, obj.round.meeting)
        return obj

    def perform_create(self, serializer):
        require_organizer(self.request.user, serializer.validated_data["round"].meeting)
        serializer.save()

    def perform_destroy(self, instance):
        if instance.round.status in ["completed", "cancelled"]:
            raise ValidationError("Сначала откройте партию для исправлений.")
        instance.delete()


class AnalyticsView(APIView):
    permission_classes = [permissions.IsAdminUser]

    @extend_schema(
        responses=inline_serializer(
            name="Analytics",
            fields={
                "popular_games": inline_serializer(
                    name="PopularGame",
                    fields={
                        "id": serializers.IntegerField(),
                        "title": serializers.CharField(),
                        "registrations": serializers.IntegerField(),
                    },
                    many=True,
                ),
                "meeting_occupancy": inline_serializer(
                    name="MeetingOccupancy",
                    fields={
                        "id": serializers.IntegerField(),
                        "title": serializers.CharField(),
                        "capacity": serializers.IntegerField(),
                        "registered": serializers.IntegerField(),
                        "occupancy_percent": serializers.FloatField(),
                    },
                    many=True,
                ),
                "player_attendance": inline_serializer(
                    name="PlayerAttendance",
                    fields={
                        "id": serializers.IntegerField(),
                        "user__username": serializers.CharField(),
                        "attended": serializers.IntegerField(),
                        "absent": serializers.IntegerField(),
                        "attendance_percent": serializers.FloatField(allow_null=True),
                    },
                    many=True,
                ),
                "leaderboard": inline_serializer(
                    name="LeaderboardEntry",
                    fields={
                        "id": serializers.IntegerField(),
                        "user__username": serializers.CharField(),
                        "wins": serializers.IntegerField(),
                    },
                    many=True,
                ),
            },
        )
    )
    def get(self, request):
        return Response({key: list(query()) for key, query in ANALYTICS_QUERIES.items()})


def popular_games():
    return (
        BoardGame.objects.annotate(
            registrations=Count(
                "meetings__participations",
                filter=~Q(meetings__participations__status="cancelled"),
                distinct=True,
            )
        )
        .order_by("-registrations", "id")
        .values("id", "title", "registrations")
    )


def meeting_occupancy():
    return (
        Meeting.objects.annotate(
            registered=Count("participations", filter=~Q(participations__status="cancelled"))
        )
        .annotate(occupancy_percent=100.0 * Cast(F("registered"), FloatField()) / F("capacity"))
        .order_by("id")
        .values("id", "title", "capacity", "registered", "occupancy_percent")
    )


def player_attendance():
    return (
        Player.objects.annotate(
            attended=Count("participations", filter=Q(participations__status="attended")),
            absent=Count("participations", filter=Q(participations__status="absent")),
        )
        .annotate(
            attendance_percent=100.0
            * Cast(F("attended"), FloatField())
            / NullIf(F("attended") + F("absent"), Value(0))
        )
        .order_by("id")
        .values("id", "user__username", "attended", "absent", "attendance_percent")
    )


def leaderboard():
    return (
        Player.objects.annotate(
            wins=Count(
                "participations__results",
                filter=Q(
                    participations__results__place=1,
                    participations__results__status="finished",
                    participations__results__round__status="completed",
                ),
            )
        )
        .order_by("-wins", "id")
        .values("id", "user__username", "wins")
    )


ANALYTICS_QUERIES = {
    "popular_games": popular_games,
    "meeting_occupancy": meeting_occupancy,
    "player_attendance": player_attendance,
    "leaderboard": leaderboard,
}


class PopularGamesView(APIView):
    @extend_schema(
        summary="Популярность игр",
        responses=inline_serializer(
            name="PopularGameResponse",
            fields={
                "id": serializers.IntegerField(),
                "title": serializers.CharField(),
                "registrations": serializers.IntegerField(),
            },
            many=True,
        ),
    )
    def get(self, request):
        return Response(list(popular_games()))


class MeetingOccupancyView(APIView):
    permission_classes = [permissions.IsAdminUser]

    @extend_schema(
        summary="Заполненность встреч",
        responses=inline_serializer(
            name="MeetingOccupancyResponse",
            fields={
                "id": serializers.IntegerField(),
                "title": serializers.CharField(),
                "capacity": serializers.IntegerField(),
                "registered": serializers.IntegerField(),
                "occupancy_percent": serializers.FloatField(),
            },
            many=True,
        ),
    )
    def get(self, request):
        return Response(list(meeting_occupancy()))


class PlayerAttendanceView(APIView):
    permission_classes = [permissions.IsAdminUser]

    @extend_schema(
        summary="Посещаемость игроков",
        responses=inline_serializer(
            name="PlayerAttendanceResponse",
            fields={
                "id": serializers.IntegerField(),
                "user__username": serializers.CharField(),
                "attended": serializers.IntegerField(),
                "absent": serializers.IntegerField(),
                "attendance_percent": serializers.FloatField(allow_null=True),
            },
            many=True,
        ),
    )
    def get(self, request):
        return Response(list(player_attendance()))


class LeaderboardView(APIView):
    @extend_schema(
        summary="Рейтинг побед игроков",
        responses=inline_serializer(
            name="LeaderboardEntryResponse",
            fields={
                "id": serializers.IntegerField(),
                "user__username": serializers.CharField(),
                "wins": serializers.IntegerField(),
            },
            many=True,
        ),
    )
    def get(self, request):
        return Response(list(leaderboard()))
