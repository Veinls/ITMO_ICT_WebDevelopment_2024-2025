from django.db import transaction
from rest_framework import serializers

from .models import Profession, Skill, SkillOfWarrior, Warrior


class ProfessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profession
        fields = ["id", "title", "description"]


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ["id", "title"]


class SkillLevelSerializer(serializers.ModelSerializer):
    skill = SkillSerializer(read_only=True)

    class Meta:
        model = SkillOfWarrior
        fields = ["id", "skill", "level"]


class WarriorReadSerializer(serializers.ModelSerializer):
    profession = ProfessionSerializer(read_only=True)
    skill = SkillSerializer(many=True, read_only=True)
    skill_levels = SkillLevelSerializer(many=True, read_only=True)
    race_display = serializers.CharField(source="get_race_display", read_only=True)

    class Meta:
        model = Warrior
        fields = [
            "id",
            "race",
            "race_display",
            "name",
            "level",
            "profession",
            "skill",
            "skill_levels",
        ]


class SkillAssignmentSerializer(serializers.Serializer):
    skill = serializers.PrimaryKeyRelatedField(queryset=Skill.objects.all())
    level = serializers.IntegerField(min_value=0)


class WarriorWriteSerializer(serializers.ModelSerializer):
    skills = SkillAssignmentSerializer(many=True, required=False, write_only=True)

    class Meta:
        model = Warrior
        fields = ["id", "race", "name", "level", "profession", "skills"]

    def validate_skills(self, value):
        ids = [row["skill"].pk for row in value]
        if len(ids) != len(set(ids)):
            raise serializers.ValidationError("Один навык нельзя указать дважды.")
        return value

    @transaction.atomic
    def create(self, validated_data):
        skills = validated_data.pop("skills", [])
        warrior = super().create(validated_data)
        self.save_skills(warrior, skills)
        return warrior

    @transaction.atomic
    def update(self, instance, validated_data):
        skills = validated_data.pop("skills", None)
        # Сериализуем одновременные изменения состава навыков одного воина.
        instance = Warrior.objects.select_for_update().get(pk=instance.pk)
        instance = super().update(instance, validated_data)
        if skills is not None:
            instance.skill_levels.all().delete()
            self.save_skills(instance, skills)
        return instance

    def save_skills(self, warrior, skills):
        SkillOfWarrior.objects.bulk_create(
            [SkillOfWarrior(warrior=warrior, **row) for row in skills]
        )
