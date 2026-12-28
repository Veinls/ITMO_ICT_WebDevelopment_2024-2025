from .models import Meeting, Participation, RoundResult

EVENT_STATUSES = Meeting.Status.choices
PARTICIPATION_STATUSES = Participation.Status.choices
RESULT_STATUSES = RoundResult.Status.choices
