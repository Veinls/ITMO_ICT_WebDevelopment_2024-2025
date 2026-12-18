from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Profession(models.Model):
    title = models.CharField(max_length=120, unique=True)
    description = models.TextField()

    def __str__(self):
        return self.title


class Skill(models.Model):
    title = models.CharField(max_length=120, unique=True)

    def __str__(self):
        return self.title


class Warrior(models.Model):
    class Race(models.TextChoices):
        STUDENT = "s", "student"
        DEVELOPER = "d", "developer"
        TEAMLEAD = "t", "teamlead"

    race = models.CharField(max_length=1, choices=Race.choices)
    name = models.CharField(max_length=120)
    level = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    skill = models.ManyToManyField(Skill, through="SkillOfWarrior", related_name="warriors")
    profession = models.ForeignKey(
        Profession, on_delete=models.CASCADE, related_name="warriors", blank=True, null=True
    )

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(level__gte=0), name="warrior_level_nonnegative")
        ]

    def __str__(self):
        return self.name


class SkillOfWarrior(models.Model):
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="warrior_levels")
    warrior = models.ForeignKey(Warrior, on_delete=models.CASCADE, related_name="skill_levels")
    level = models.IntegerField(validators=[MinValueValidator(0)])

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["warrior", "skill"], name="unique_warrior_skill"),
            models.CheckConstraint(condition=Q(level__gte=0), name="skill_level_nonnegative"),
        ]
