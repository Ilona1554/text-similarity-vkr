"""Сформированные отчёты по результатам проверок."""
from django.conf import settings
from django.db import models


class GeneratedReport(models.Model):
    """Файл отчёта, сформированный из результата сравнения."""

    class Format(models.TextChoices):
        DOCX = "docx", "DOCX"
        XLSX = "xlsx", "XLSX"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Владелец",
        on_delete=models.CASCADE,
        related_name="reports",
    )
    comparison = models.ForeignKey(
        "similarity.Comparison",
        verbose_name="Сравнение",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="reports",
    )
    title = models.CharField("Название отчёта", max_length=255)
    format = models.CharField("Формат", max_length=8, choices=Format.choices, default=Format.DOCX)
    file = models.FileField("Файл", upload_to="reports/%Y/%m/%d/")
    created_at = models.DateTimeField("Создан", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "Отчёт"
        verbose_name_plural = "Отчёты"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.title} ({self.format})"
