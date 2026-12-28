from django.contrib import admin

from .models import BoardGame, GameRound, Meeting, Participation, Player, RoundResult, Venue

for model in [BoardGame, GameRound, Meeting, Participation, Player, RoundResult, Venue]:
    admin.site.register(model)
