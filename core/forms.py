"""Формы служебных разделов."""
from django import forms

from core.models import Feedback


class FeedbackForm(forms.ModelForm):
    """Форма обратной связи."""

    class Meta:
        model = Feedback
        fields = ["name", "email", "subject", "message"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Иванов Иван"}),
            "email": forms.EmailInput(attrs={"class": "form-control", "placeholder": "name@example.com"}),
            "subject": forms.TextInput(attrs={"class": "form-control", "placeholder": "Тема обращения"}),
            "message": forms.Textarea(
                attrs={"class": "form-control", "rows": 6, "placeholder": "Опишите вопрос или предложение"}
            ),
        }
