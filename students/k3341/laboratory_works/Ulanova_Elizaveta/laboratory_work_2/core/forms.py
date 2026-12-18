from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from .models import Reservation, Review


class RegistrationForm(UserCreationForm):
    class Meta:
        model = get_user_model()
        fields = ["username", "first_name", "last_name"]


class ReservationForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = ["participants_count", "contact_phone"]


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["rating", "text"]
