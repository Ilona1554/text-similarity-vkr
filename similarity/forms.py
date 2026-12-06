"""Формы раздела сравнения текстов."""
from __future__ import annotations

from pathlib import Path

from django import forms
from django.core.exceptions import ValidationError

from documents.models import Document
from documents.services import extract_text, validate_upload

MIN_TEXT_LENGTH = 30


def _snippet(text: str, limit: int = 48) -> str:
    """Название для вставленного текста — первые слова, а не общая подпись."""
    compact = " ".join(text.split())
    if len(compact) <= limit:
        return compact
    cut = compact[:limit]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" ,.;:") + "…"


def _document_choices(user):
    queryset = Document.objects.filter(status=Document.Status.EXTRACTED)
    if not getattr(user, "is_analyst_role", False):
        queryset = queryset.filter(owner=user)
    return queryset.order_by("-created_at")


class CompareForm(forms.Form):
    """Сравнение пары текстов: файл, документ из базы или вставленный текст.

    Приоритет источника: загруженный файл → вставленный текст → выбранный документ.
    """

    left_file = forms.FileField(
        label="Файл (TXT, DOCX, PDF)",
        required=False,
        widget=forms.ClearableFileInput(
            attrs={"class": "form-control", "accept": ".txt,.docx,.pdf"}
        ),
    )
    left_document = forms.ModelChoiceField(
        label="…или выбрать документ из загруженных",
        queryset=Document.objects.none(),
        required=False,
        empty_label="— не выбран —",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    left_text = forms.CharField(
        label="…или вставить текст",
        required=False,
        widget=forms.Textarea(
            attrs={"class": "form-control", "rows": 8, "placeholder": "Вставьте текст"}
        ),
    )

    right_file = forms.FileField(
        label="Файл (TXT, DOCX, PDF)",
        required=False,
        widget=forms.ClearableFileInput(
            attrs={"class": "form-control", "accept": ".txt,.docx,.pdf"}
        ),
    )
    right_document = forms.ModelChoiceField(
        label="…или выбрать документ из загруженных",
        queryset=Document.objects.none(),
        required=False,
        empty_label="— не выбран —",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    right_text = forms.CharField(
        label="…или вставить текст",
        required=False,
        widget=forms.Textarea(
            attrs={"class": "form-control", "rows": 8, "placeholder": "Вставьте текст"}
        ),
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        choices = _document_choices(user) if user else Document.objects.none()
        self.fields["left_document"].queryset = choices
        self.fields["right_document"].queryset = choices

    def _resolve(self, prefix: str, cleaned: dict) -> tuple[str, Document | None, str]:
        """Определить текст, документ и название для одной стороны сравнения."""
        uploaded = cleaned.get(f"{prefix}_file")
        document = cleaned.get(f"{prefix}_document")
        text = (cleaned.get(f"{prefix}_text") or "").strip()

        if uploaded:
            try:
                validate_upload(uploaded)
                text = extract_text(uploaded.name, uploaded.read())
            except ValidationError as exc:
                self.add_error(f"{prefix}_file", exc)
                return "", None, ""
            return text, None, Path(uploaded.name).stem

        if text:
            return text, None, _snippet(text)

        if document is not None:
            return document.content, document, document.title

        return "", None, ""

    def clean(self):
        cleaned = super().clean()

        left_text, left_document, left_title = self._resolve("left", cleaned)
        right_text, right_document, right_title = self._resolve("right", cleaned)

        if self.errors:
            return cleaned

        if len(left_text) < MIN_TEXT_LENGTH or len(right_text) < MIN_TEXT_LENGTH:
            raise ValidationError(
                f"Для сравнения нужны два текста длиной не менее {MIN_TEXT_LENGTH} символов каждый."
            )

        cleaned["resolved_left_text"] = left_text
        cleaned["resolved_right_text"] = right_text
        cleaned["resolved_left_document"] = left_document
        cleaned["resolved_right_document"] = right_document
        cleaned["resolved_left_title"] = left_title
        cleaned["resolved_right_title"] = right_title
        return cleaned


class SearchForm(forms.Form):
    """Поиск похожих документов среди источников."""

    query = forms.CharField(
        label="Текст для поиска",
        widget=forms.Textarea(
            attrs={"class": "form-control", "rows": 7, "placeholder": "Вставьте фрагмент или весь текст"}
        ),
    )
    limit = forms.ChoiceField(
        label="Сколько результатов показать",
        choices=[(5, "5"), (10, "10"), (20, "20")],
        initial=10,
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def clean_query(self):
        query = self.cleaned_data["query"].strip()
        if len(query) < 20:
            raise forms.ValidationError("Введите не менее 20 символов.")
        return query
