from django.contrib import admin

from .models import Profession, Skill, SkillOfWarrior, Warrior

for model in [Profession, Skill, SkillOfWarrior, Warrior]:
    admin.site.register(model)
