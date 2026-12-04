"""Модели машинного обучения: датасеты, модели, запуски обучения, метрики."""
from django.conf import settings
from django.db import models


class Dataset(models.Model):
    """Набор данных для обучения и оценки моделей."""

    class Source(models.TextChoices):
        BUILTIN = "builtin", "Встроенный (загружен в репозиторий)"
        UPLOAD = "upload", "Загружен через интерфейс"
        URL = "url", "Внешний источник по ссылке"

    name = models.CharField("Название", max_length=255, unique=True)
    slug = models.CharField(
        "Код встроенного набора",
        max_length=32,
        blank=True,
        db_index=True,
        help_text="ru / mrpc для встроенных наборов; пусто для загруженных",
    )
    description = models.TextField("Описание", blank=True)
    source = models.CharField("Источник", max_length=16, choices=Source.choices, default=Source.BUILTIN)
    source_url = models.URLField("Ссылка на источник", blank=True)
    file = models.FileField("Файл датасета", upload_to="datasets/", blank=True)
    rows = models.PositiveIntegerField("Количество пар", default=0)
    positive_ratio = models.FloatField("Доля положительных примеров", null=True, blank=True)
    is_active = models.BooleanField("Активен", default=True, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Загрузил",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="datasets",
    )
    created_at = models.DateTimeField("Создан", auto_now_add=True)

    class Meta:
        verbose_name = "Набор данных"
        verbose_name_plural = "Наборы данных"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.name} ({self.rows} пар)"


class MLModel(models.Model):
    """Обученная модель, сохранённая в файл."""

    class Kind(models.TextChoices):
        BASELINE = "baseline", "Baseline (TF-IDF + признаки)"
        DL = "dl", "DL (эмбеддинги + классификатор)"

    name = models.CharField("Название", max_length=255)
    kind = models.CharField("Тип модели", max_length=16, choices=Kind.choices, default=Kind.BASELINE)
    version = models.CharField("Версия", max_length=32, default="1.0")
    file = models.FileField("Файл модели", upload_to="models/", blank=True)
    params = models.JSONField("Гиперпараметры", default=dict, blank=True)
    metrics = models.JSONField("Метрики качества", default=dict, blank=True)
    threshold = models.FloatField("Порог отсечения", default=0.5)
    is_active = models.BooleanField("Активна", default=False, db_index=True)
    trained_at = models.DateTimeField("Обучена", null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Обучил",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="models",
    )
    created_at = models.DateTimeField("Создана", auto_now_add=True)

    class Meta:
        verbose_name = "Модель"
        verbose_name_plural = "Модели"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "version"], name="uniq_model_name_version"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} v{self.version}"

    @property
    def accuracy(self) -> float | None:
        return (self.metrics or {}).get("accuracy")

    @property
    def f1(self) -> float | None:
        return (self.metrics or {}).get("f1")

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.is_active:
            MLModel.objects.exclude(pk=self.pk).update(is_active=False)


class TrainingRun(models.Model):
    """Запуск обучения модели: параметры, лог, метрики."""

    class Status(models.TextChoices):
        PENDING = "pending", "Ожидает"
        RUNNING = "running", "Выполняется"
        DONE = "done", "Завершено"
        FAILED = "failed", "Ошибка"

    dataset = models.ForeignKey(
        Dataset, verbose_name="Набор данных", on_delete=models.PROTECT, related_name="runs"
    )
    model = models.ForeignKey(
        MLModel,
        verbose_name="Результат обучения",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="runs",
    )
    params = models.JSONField("Параметры обучения", default=dict, blank=True)
    metrics = models.JSONField("Метрики", default=dict, blank=True)
    status = models.CharField(
        "Статус", max_length=16, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    log = models.TextField("Журнал обучения", blank=True)
    started_at = models.DateTimeField("Начато", auto_now_add=True)
    finished_at = models.DateTimeField("Завершено", null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Запустил",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="training_runs",
    )

    class Meta:
        verbose_name = "Запуск обучения"
        verbose_name_plural = "Запуски обучения"
        ordering = ["-started_at"]

    def __str__(self) -> str:
        return f"Обучение #{self.pk} — {self.dataset.name}"

    @property
    def duration_seconds(self) -> float | None:
        if not self.finished_at:
            return None
        return (self.finished_at - self.started_at).total_seconds()


class Metric(models.Model):
    """Отдельная метрика запуска обучения (для графиков и сравнения версий)."""

    training_run = models.ForeignKey(
        TrainingRun, verbose_name="Запуск", on_delete=models.CASCADE, related_name="metric_rows"
    )
    name = models.CharField("Метрика", max_length=64)
    value = models.FloatField("Значение")

    class Meta:
        verbose_name = "Метрика"
        verbose_name_plural = "Метрики"
        ordering = ["training_run", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["training_run", "name"], name="uniq_metric_per_run"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name}={self.value:.4f}"
