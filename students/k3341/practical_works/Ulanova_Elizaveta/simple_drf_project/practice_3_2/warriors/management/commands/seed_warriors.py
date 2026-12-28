from django.core.management.base import BaseCommand
from django.db import transaction

from warriors.models import Profession, Skill, SkillOfWarrior, Warrior


class Command(BaseCommand):
    help = "Создать демонстрационных воинов, профессии и навыки."

    @transaction.atomic
    def handle(self, *args, **options):
        profession, _ = Profession.objects.get_or_create(
            title="Разработчик", defaults={"description": "Разрабатывает программное обеспечение"}
        )
        analyst, _ = Profession.objects.get_or_create(
            title="Аналитик", defaults={"description": "Анализирует требования"}
        )
        skills = [
            Skill.objects.get_or_create(title=title)[0]
            for title in ["Python", "SQL", "Командная работа"]
        ]
        for name, race, level, prof, indexes in [
            ("Алексей", "s", 10, profession, [0, 1]),
            ("Мария", "d", 30, analyst, [1, 2]),
            ("Олег", "t", 50, profession, [0, 2]),
        ]:
            warrior, _ = Warrior.objects.get_or_create(
                name=name, defaults={"race": race, "level": level, "profession": prof}
            )
            for i in indexes:
                SkillOfWarrior.objects.get_or_create(
                    warrior=warrior, skill=skills[i], defaults={"level": level + i}
                )
        self.stdout.write(
            self.style.SUCCESS("Готово: 3 воина, 2 профессии, 3 навыка, 6 связей с уровнями.")
        )
