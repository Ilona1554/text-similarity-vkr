"""Результаты сравнения текстов и найденные совпадающие фрагменты."""
from django.conf import settings
from django.db import models


class Comparison(models.Model):
    """Одна операция сравнения: пара документов или документ против корпуса."""

    class Mode(models.TextChoices):
        PAIR = "pair", "Пара текстов"
        CORPUS = "corpus", "Поиск по источникам"

    class Verdict(models.TextChoices):
        DUPLICATE = "duplicate", "Полное совпадение"
        PARAPHRASE = "paraphrase", "Пересказ / высокая близость"
        RELATED = "related", "Тематическая близость"
        DIFFERENT = "different", "Разные тексты"
        UNKNOWN = "unknown", "Не определено"

    class VerdictSource(models.TextChoices):
        METRICS = "metrics", "По метрикам"
        MODEL = "model", "По модели"
        HYBRID = "hybrid", "Метрики + модель"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Автор проверки",
        on_delete=models.CASCADE,
        related_name="comparisons",
    )
    mode = models.CharField("Режим", max_length=16, choices=Mode.choices, default=Mode.PAIR)

    left_document = models.ForeignKey(
        "documents.Document",
        verbose_name="Левый документ",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="comparisons_as_left",
    )
    right_document = models.ForeignKey(
        "documents.Document",
        verbose_name="Правый документ",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="comparisons_as_right",
    )
    left_title = models.CharField("Название левого текста", max_length=255, blank=True)
    right_title = models.CharField("Название правого текста", max_length=255, blank=True)
    left_text = models.TextField("Левый текст", blank=True)
    right_text = models.TextField("Правый текст", blank=True)

    scores = models.JSONField("Метрики схожести", default=dict, blank=True)
    probability = models.FloatField("Вероятность близости (модель)", null=True, blank=True)
    verdict = models.CharField(
        "Вердикт", max_length=16, choices=Verdict.choices, default=Verdict.UNKNOWN, db_index=True
    )
    verdict_metrics = models.CharField(
        "Вердикт по метрикам",
        max_length=16,
        choices=Verdict.choices,
        default=Verdict.UNKNOWN,
    )
    verdict_model = models.CharField(
        "Вердикт по модели",
        max_length=16,
        choices=Verdict.choices,
        default=Verdict.UNKNOWN,
    )
    verdict_source = models.CharField(
        "Источник вердикта",
        max_length=8,
        choices=VerdictSource.choices,
        default=VerdictSource.METRICS,
        db_index=True,
    )
    model_used = models.ForeignKey(
        "ml.MLModel",
        verbose_name="Использованная модель",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="comparisons",
    )
    duration_ms = models.PositiveIntegerField("Длительность, мс", default=0)
    created_at = models.DateTimeField("Создано", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "Сравнение текстов"
        verbose_name_plural = "Сравнения текстов"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["owner", "-created_at"]),
            models.Index(fields=["verdict"]),
        ]

    def __str__(self) -> str:
        return f"{self.left_title or 'Текст 1'} ↔ {self.right_title or 'Текст 2'}"

    @property
    def cosine(self) -> float | None:
        return (self.scores or {}).get("cosine")

    @property
    def jaccard(self) -> float | None:
        return (self.scores or {}).get("jaccard")

    @property
    def verdict_model_label(self) -> str:
        """Подпись вердикта модели: модель бинарная, категории «близость» у неё нет."""
        if self.verdict_model == self.Verdict.PARAPHRASE:
            return "Пересказ"
        if self.verdict_model == self.Verdict.DIFFERENT:
            return "Не пересказ"
        return "Не уверена"

    @property
    def verdict_conflict(self) -> bool:
        """Реальное противоречие: метрики видят пересказ, а модель уверенно отрицает."""
        return (
            self.probability is not None
            and self.verdict_model == self.Verdict.DIFFERENT
            and self.verdict_metrics in {self.Verdict.DUPLICATE, self.Verdict.PARAPHRASE}
        )

    @property
    def verdict_refinement(self) -> bool:
        """Модель уточняет: нашла пересказ там, где метрики видят только близость."""
        return (
            self.probability is not None
            and self.verdict_model == self.Verdict.PARAPHRASE
            and self.verdict_metrics in {self.Verdict.RELATED, self.Verdict.DIFFERENT}
        )


class MatchFragment(models.Model):
    """Совпавший фрагмент: интервалы в левом и правом текстах."""

    comparison = models.ForeignKey(
        Comparison, verbose_name="Сравнение", on_delete=models.CASCADE, related_name="fragments"
    )
    left_start = models.PositiveIntegerField("Начало в левом тексте", default=0)
    left_end = models.PositiveIntegerField("Конец в левом тексте", default=0)
    right_start = models.PositiveIntegerField("Начало в правом тексте", default=0)
    right_end = models.PositiveIntegerField("Конец в правом тексте", default=0)
    similarity = models.FloatField("Схожесть фрагмента", default=0.0)
    text = models.TextField("Фрагмент левого текста", blank=True)
    matched_text = models.TextField("Фрагмент правого текста", blank=True)

    class Meta:
        verbose_name = "Совпавший фрагмент"
        verbose_name_plural = "Совпавшие фрагменты"
        ordering = ["-similarity", "left_start"]

    def __str__(self) -> str:
        return f"{self.left_start}–{self.left_end} ({self.similarity:.2f})"
