"""Формы раздела документов."""
from django import forms
from django.core.exceptions import ValidationError

from documents.services.ingestion import validate_upload


class DocumentUploadForm(forms.Form):
    """Загрузка документа на проверку или в корпус."""

    file = forms.FileField(
        label="Файл документа",
        help_text="TXT, DOCX или PDF, не более 25 МБ",
        widget=forms.ClearableFileInput(
            attrs={"class": "form-control", "accept": ".txt,.docx,.pdf"}
        ),
    )
    title = forms.CharField(
        label="Название (необязательно)",
        required=False,
        max_length=255,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Например: Курсовая работа, глава 2"}
        ),
    )
    is_corpus = forms.BooleanField(
        label="Сделать источником для поиска совпадений",
        required=False,
        help_text=(
            "Источник — эталонный документ (учебник, статья, работа прошлых лет). "
            "С ним сравниваются проверяемые работы. Обычные загруженные документы "
            "в поиск по источникам не попадают."
        ),
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    def clean_file(self):
        uploaded = self.cleaned_data["file"]
        try:
            validate_upload(uploaded)
        except ValidationError as exc:
            raise forms.ValidationError(exc.messages) from exc
        return uploaded
