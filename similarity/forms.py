"""Формы раздела сравнения текстов."""
from __future__ import annotations

from django import forms

from documents.models import Document


def _document_choices(user):
    queryset = Document.objects.filter(status=Document.Status.EXTRACTED)
    if not getattr(user, "is_analyst_role", False):
        queryset = queryset.filter(owner=user)
    return queryset.order_by("-created_at")


class CompareForm(forms.Form):
    """Сравнение пары текстов: из документов или вставкой вручную."""

    left_document = forms.ModelChoiceField(
        label="Левый документ",
        queryset=Document.objects.none(),
        required=False,
        empty_label="— выбрать документ —",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    left_text = forms.CharField(
        label="Левый текст",
        required=False,
        widget=forms.Textarea(
            attrs={"class": "form-control", "rows": 9, "placeholder": "Вставьте текст или выберите документ выше"}
        ),
    )
    right_document = forms.ModelChoiceField(
        label="Правый документ",
        queryset=Document.objects.none(),
        required=False,
        empty_label="— выбрать документ —",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    right_text = forms.CharField(
        label="Правый текст",
        required=False,
        widget=forms.Textarea(
            attrs={"class": "form-control", "rows": 9, "placeholder": "Вставьте текст или выберите документ выше"}
        ),
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        choices = _document_choices(user) if user else Document.objects.none()
        self.fields["left_document"].queryset = choices
        self.fields["right_document"].queryset = choices

    def clean(self):
        cleaned = super().clean()
        left = (cleaned.get("left_text") or "").strip() or self._document_text(cleaned.get("left_document"))
        right = (cleaned.get("right_text") or "").strip() or self._document_text(cleaned.get("right_document"))

        if len(left) < 30 or len(right) < 30:
            raise forms.ValidationError(
                "Для сравнения нужны два текста длиной не менее 30 символов каждый."
            )
        cleaned["resolved_left_text"] = left
        cleaned["resolved_right_text"] = right
        return cleaned

    @staticmethod
    def _document_text(document: Document | None) -> str:
        return document.content if document else ""


class SearchForm(forms.Form):
    """Поиск похожих документов в корпусе."""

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
