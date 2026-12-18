from django.db import connection, transaction
from django.db.models import Count, F, FloatField, Q, Value
from django.db.models.functions import Cast, NullIf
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
        # Ограничения уже созданных партий не должны изменяться задним числом.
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

    @action(detail=True, methods=["get"])
    def participants(self, request, pk=None):
        # M:N через through; отменённые записи исключаем из текущего состава.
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
    def get(self, request):
        popular = (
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
        occupancy = (
            Meeting.objects.annotate(
                registered=Count("participations", filter=~Q(participations__status="cancelled"))
            )
            .annotate(occupancy_percent=100.0 * Cast(F("registered"), FloatField()) / F("capacity"))
            .order_by("id")
            .values("id", "title", "capacity", "registered", "occupancy_percent")
        )
        attendance = (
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
        leaders = (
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
        return Response(
            {
                "popular_games": list(popular),
                "meeting_occupancy": list(occupancy),
                "player_attendance": list(attendance),
                "leaderboard": list(leaders),
            }
        )
