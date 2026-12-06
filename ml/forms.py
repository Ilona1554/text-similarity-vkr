"""Формы ML-раздела."""
from __future__ import annotations

import csv
import io

from django import forms
from django.core.exceptions import ValidationError

from ml.models import Dataset, MLModel

CSV_COLUMNS = {"text1", "text2", "label"}


class DatasetUploadForm(forms.ModelForm):
    """Загрузка собственного набора пар текстов в CSV."""

    class Meta:
        model = Dataset
        fields = ["name", "description", "file"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Например: корпус документов"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "file": forms.ClearableFileInput(attrs={"class": "form-control", "accept": ".csv"}),
        }
        help_texts = {
            "file": "CSV с колонками text1, text2, label (1 — пересказ, 0 — нет)",
        }

    def clean_file(self):
        uploaded = self.cleaned_data["file"]
        if not uploaded.name.lower().endswith(".csv"):
            raise forms.ValidationError("Загрузите файл в формате CSV.")

        raw = uploaded.read().decode("utf-8-sig", errors="replace")
        uploaded.seek(0)

        reader = csv.DictReader(io.StringIO(raw))
        if not reader.fieldnames or not CSV_COLUMNS.issubset(set(reader.fieldnames)):
            raise forms.ValidationError(
                "В CSV должны быть колонки text1, text2, label."
            )

        rows = list(reader)
        if len(rows) < 30:
            raise forms.ValidationError("Нужно не менее 30 строк для обучения.")
        if any(row["label"] not in {"0", "1"} for row in rows):
            raise forms.ValidationError("Колонка label должна содержать только 0 или 1.")

        self._rows_count = len(rows)
        self._positive_ratio = round(
            sum(int(row["label"]) for row in rows) / len(rows), 4
        )
        return uploaded

    def save(self, commit: bool = True):
        dataset = super().save(commit=False)
        dataset.source = Dataset.Source.UPLOAD
        dataset.slug = ""
        dataset.rows = getattr(self, "_rows_count", 0)
        dataset.positive_ratio = getattr(self, "_positive_ratio", None)
        if commit:
            dataset.save()
        return dataset


class TrainForm(forms.Form):
    """Запуск обучения модели."""

    dataset = forms.ModelChoiceField(
        label="Набор данных",
        queryset=Dataset.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    model_kind = forms.ChoiceField(
        label="Тип модели",
        choices=[
            ("lexical", "Лексические признаки (быстро, ~1–2 мин)"),
            ("embeddings", "Лексические + эмбеддинги rubert-tiny2 (медленнее, ~5 мин)"),
        ],
        initial="lexical",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["dataset"].queryset = Dataset.objects.filter(is_active=True).order_by("name")


class ModelUploadForm(forms.Form):
    """Загрузка готовой модели из файла."""

    name = forms.CharField(
        label="Название модели",
        max_length=255,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    kind = forms.ChoiceField(
        label="Тип модели",
        choices=MLModel.Kind.choices,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    file = forms.FileField(
        label="Файл модели (.pkl)",
        widget=forms.ClearableFileInput(
            attrs={"class": "form-control", "accept": ".pkl,application/octet-stream"}
        ),
    )

    def clean_file(self):
        uploaded = self.cleaned_data["file"]
        if not uploaded.name.lower().endswith(".pkl"):
            raise forms.ValidationError("Ожидается файл модели в формате .pkl.")

        raw = uploaded.read()
        uploaded.seek(0)

        import io

        import joblib

        try:
            model = joblib.load(io.BytesIO(raw))
        except Exception as exc:  # noqa: BLE001 - любой сбой чтения = неверный файл
            raise forms.ValidationError(
                "Файл не удалось прочитать как модель. Загрузите .pkl, "
                "сохранённый этим приложением."
            ) from exc

        if not (hasattr(model, "predict_proba") or hasattr(model, "predict")):
            raise forms.ValidationError(
                "Объект в файле не является моделью: нет метода predict/predict_proba."
            )
        return uploaded
