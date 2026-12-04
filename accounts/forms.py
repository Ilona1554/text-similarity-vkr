"""Формы профиля пользователя."""
from django import forms

from accounts.models import User


class ProfileForm(forms.ModelForm):
    """Редактирование собственных данных пользователя."""

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "organization", "position"]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "organization": forms.TextInput(attrs={"class": "form-control"}),
            "position": forms.TextInput(attrs={"class": "form-control"}),
        }
