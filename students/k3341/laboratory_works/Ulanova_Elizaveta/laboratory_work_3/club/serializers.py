from copy import copy

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import BoardGame, GameRound, Meeting, Participation, Player, RoundResult, Venue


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
        if isinstance(obj, RoundResult) and obj.round.status in ["completed", "cancelled"]:
            raise serializers.ValidationError(
                "Сначала переведите партию в статус active или planned."
            )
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
        if not self.instance:
            try:
                attrs["organizer"] = self.context["request"].user.player
            except Player.DoesNotExist as exc:
                raise serializers.ValidationError("Сначала создайте профиль игрока.") from exc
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
