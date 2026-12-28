from copy import copy

from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from djoser.serializers import UserSerializer as DjoserUserSerializer
from rest_framework import serializers

from .models import BoardGame, GameRound, Meeting, Participation, Player, RoundResult, Venue


class CurrentUserSerializer(DjoserUserSerializer):
    class Meta(DjoserUserSerializer.Meta):
        fields = (*DjoserUserSerializer.Meta.fields, "is_staff")
        read_only_fields = ("is_staff",)


class CleanModelSerializer(serializers.ModelSerializer):
    """Выполняет модельную валидацию и при PATCH, и при POST."""

    def validate(self, attrs):
        obj = copy(self.instance) if self.instance is not None else self.Meta.model()
        for name, value in attrs.items():
            setattr(obj, name, value)
        if self.instance:
            old = self.Meta.model.objects.get(pk=self.instance.pk)
            immutable = {
                Player: ["user_id"],
                Participation: ["meeting_id", "player_id"],
                GameRound: ["meeting_id"],
                RoundResult: ["round_id", "participation_id"],
            }.get(self.Meta.model, [])
            for field in immutable:
                if getattr(old, field) != getattr(obj, field):
                    raise serializers.ValidationError(
                        {field.removesuffix("_id"): "Связь нельзя изменить; создайте новую запись."}
                    )
        if (
            isinstance(obj, GameRound)
            and not self.instance
            and obj.meeting_id
            and obj.meeting.status in ["completed", "cancelled"]
        ):
            raise serializers.ValidationError(
                "Нельзя добавить партию к завершённой или отменённой встрече."
            )
        if (
            isinstance(obj, GameRound)
            and obj.meeting_id
            and obj.meeting.approval_status != "approved"
        ):
            raise serializers.ValidationError("Партии доступны только для подтверждённой встречи.")
        if isinstance(obj, GameRound) and obj.meeting_id and obj.status in ["active", "completed"]:
            old_status = self.instance.status if self.instance else None
            if old_status not in ["active", "completed"]:
                meeting = obj.meeting
                if meeting.status in ["completed", "cancelled"]:
                    raise serializers.ValidationError(
                        {"status": "Нельзя начать партию завершённой или отменённой встречи."}
                    )
                if timezone.now() < meeting.starts_at:
                    raise serializers.ValidationError(
                        {"status": "Партия может начаться не раньше времени встречи."}
                    )
                if obj.started_at and obj.started_at < meeting.starts_at:
                    raise serializers.ValidationError(
                        {"started_at": "Начало партии не может быть раньше начала встречи."}
                    )
                participants = meeting.participations.filter(
                    status__in=["registered", "attended"]
                ).count()
                if participants < meeting.game.min_players:
                    raise serializers.ValidationError(
                        {
                            "status": f"Для начала партии нужно минимум {meeting.game.min_players} записанных участников."
                        }
                    )
        if isinstance(obj, RoundResult) and not self.instance and obj.round_id:
            meeting = obj.round.meeting
            participants = meeting.participations.filter(
                status__in=["registered", "attended"]
            ).count()
            if participants < meeting.game.min_players:
                raise serializers.ValidationError(
                    f"Для добавления результата нужно минимум {meeting.game.min_players} записанных участников."
                )
        if isinstance(obj, RoundResult) and obj.round.status in ["completed", "cancelled"]:
            raise serializers.ValidationError(
                "Сначала переведите партию в статус active или planned."
            )
        if (
            isinstance(obj, Participation)
            and obj.meeting_id
            and obj.meeting.starts_at <= timezone.now()
        ):
            previous_status = self.instance.status if self.instance else None
            if previous_status is None or (
                previous_status == "cancelled" and obj.status == "registered"
            ):
                raise serializers.ValidationError(
                    "Запись закрыта: время начала встречи уже прошло."
                )
        if isinstance(obj, Participation) and obj.meeting.approval_status != "approved":
            raise serializers.ValidationError("Запись доступна только после подтверждения встречи.")
        if isinstance(obj, Participation) and obj.meeting.status != "planned":
            old = Participation.objects.filter(pk=obj.pk).first()
            if not old or (old.status == "cancelled" and obj.status != "cancelled"):
                raise serializers.ValidationError(
                    "Запись открыта только на запланированные встречи."
                )
        try:
            obj.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict if hasattr(exc, "message_dict") else exc.messages
            ) from exc
        return attrs


class PlayerSerializer(CleanModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    user = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Player
        fields = ["id", "user", "username", "bio", "experience_level", "preferred_contact"]

    def validate(self, attrs):
        if not self.instance:
            attrs["user"] = self.context["request"].user
        return super().validate(attrs)


class GameSerializer(CleanModelSerializer):
    class Meta:
        model = BoardGame
        fields = "__all__"

    def validate(self, attrs):
        if self.instance:
            minimum = attrs.get("min_players", self.instance.min_players)
            maximum = attrs.get("max_players", self.instance.max_players)
            if self.instance.meetings.exclude(
                capacity__gte=minimum, capacity__lte=maximum
            ).exists():
                raise serializers.ValidationError(
                    "Лимиты игры не должны исключать вместимость существующих встреч."
                )
        return super().validate(attrs)


class VenueSerializer(CleanModelSerializer):
    class Meta:
        model = Venue
        fields = "__all__"


class MeetingSerializer(CleanModelSerializer):
    organizer = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Meeting
        exclude = ["players"]

    def validate(self, attrs):
        request = self.context["request"]
        starts_at = attrs.get("starts_at")
        if (
            starts_at
            and (not self.instance or starts_at != self.instance.starts_at)
            and starts_at <= timezone.now()
        ):
            raise serializers.ValidationError(
                {"starts_at": "Дата и время встречи должны быть в будущем."}
            )
        if (
            self.instance
            and attrs.get("approval_status") == "approved"
            and self.instance.starts_at <= timezone.now()
        ):
            raise serializers.ValidationError(
                {
                    "starts_at": "Нельзя подтвердить заявку на прошедшее время. Создайте новую заявку."
                }
            )
        if not self.instance:
            if "approval_status" in attrs or attrs.get("status", "planned") != "planned":
                raise serializers.ValidationError(
                    "Новая встреча создаётся как заявка на рассмотрение."
                )
            try:
                attrs["organizer"] = request.user.player
            except Player.DoesNotExist as exc:
                raise serializers.ValidationError("Сначала создайте профиль игрока.") from exc
        else:
            current = self.instance
            if "approval_status" in attrs:
                if not request.user.is_staff:
                    raise serializers.ValidationError(
                        {"approval_status": "Заявки рассматривает администратор."}
                    )
                if current.approval_status != "pending" or attrs["approval_status"] not in [
                    "approved",
                    "rejected",
                ]:
                    raise serializers.ValidationError(
                        {
                            "approval_status": "Можно подтвердить или отклонить только заявку на рассмотрении."
                        }
                    )
                if len(attrs) != 1:
                    raise serializers.ValidationError(
                        "Рассмотрение заявки выполняется отдельно от изменения встречи."
                    )
            if (
                current.approval_status != "approved"
                and attrs.get("status", current.status) != "planned"
            ):
                raise serializers.ValidationError(
                    {"status": "Сначала дождитесь подтверждения встречи."}
                )
            if current.approval_status == "approved" and any(
                key in attrs and attrs[key] != getattr(current, key)
                for key in ["game", "venue", "starts_at", "capacity"]
            ):
                raise serializers.ValidationError(
                    "Площадку, игру, время и вместимость подтверждённой встречи менять нельзя. Создайте новую заявку."
                )
            if current.approval_status == "rejected" and attrs:
                raise serializers.ValidationError(
                    "Отклонённую заявку нельзя изменить; создайте новую."
                )
        return super().validate(attrs)


class ParticipationSerializer(CleanModelSerializer):
    player = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Participation
        fields = "__all__"

    def validate(self, attrs):
        if not self.instance:
            try:
                attrs["player"] = self.context["request"].user.player
            except Player.DoesNotExist as exc:
                raise serializers.ValidationError("Сначала создайте профиль игрока.") from exc
        request = self.context["request"]
        meeting = attrs.get("meeting", getattr(self.instance, "meeting", None))
        can_manage = meeting and (
            request.user.is_staff or meeting.organizer.user_id == request.user.id
        )
        if meeting and not can_manage:
            status = attrs.get("status", getattr(self.instance, "status", "registered"))
            if status in ["attended", "absent"] and "status" in attrs:
                raise serializers.ValidationError({"status": "Посещение отмечает организатор."})
            if self.instance and "status" in attrs and status != self.instance.status:
                if self.instance.status in ["attended", "absent"]:
                    raise serializers.ValidationError(
                        {"status": "Отметку посещения изменяет только организатор."}
                    )
                if meeting.status != "planned":
                    raise serializers.ValidationError(
                        {"status": "После начала встречи статус изменяет организатор."}
                    )
        return super().validate(attrs)


class RoundSerializer(CleanModelSerializer):
    class Meta:
        model = GameRound
        fields = "__all__"


class ResultSerializer(CleanModelSerializer):
    class Meta:
        model = RoundResult
        fields = "__all__"


class PublicPlayerSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = Player
        fields = ["id", "username", "bio", "experience_level"]


class ParticipationDetailSerializer(serializers.ModelSerializer):
    player = PublicPlayerSerializer(read_only=True)

    class Meta:
        model = Participation
        fields = ["id", "player", "status", "registered_at"]


class RoundDetailSerializer(serializers.ModelSerializer):
    results = ResultSerializer(many=True, read_only=True)

    class Meta:
        model = GameRound
        fields = ["id", "number", "status", "started_at", "finished_at", "results"]


class MeetingDetailSerializer(serializers.ModelSerializer):
    game = GameSerializer(read_only=True)
    venue = VenueSerializer(read_only=True)
    organizer = PublicPlayerSerializer(read_only=True)
    players = PublicPlayerSerializer(many=True, read_only=True)
    participations = ParticipationDetailSerializer(many=True, read_only=True)
    rounds = RoundDetailSerializer(many=True, read_only=True)

    class Meta:
        model = Meeting
        fields = "__all__"
