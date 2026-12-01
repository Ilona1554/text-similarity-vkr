"""Регистрация моделей ML в стандартной админке."""
from django.contrib import admin

from ml.models import Dataset, MLModel, Metric, TrainingRun


class MetricInline(admin.TabularInline):
    model = Metric
    extra = 0


@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    list_display = ("name", "source", "rows", "positive_ratio", "is_active", "created_at")
    list_filter = ("source", "is_active")
    search_fields = ("name", "description")


@admin.register(MLModel)
class MLModelAdmin(admin.ModelAdmin):
    list_display = ("name", "version", "kind", "accuracy", "f1", "threshold", "is_active", "trained_at")
    list_filter = ("kind", "is_active")
    search_fields = ("name",)
    readonly_fields = ("metrics", "params", "trained_at", "created_at")


@admin.register(TrainingRun)
class TrainingRunAdmin(admin.ModelAdmin):
    list_display = ("id", "dataset", "model", "status", "started_at", "finished_at")
    list_filter = ("status",)
    readonly_fields = ("metrics", "params", "log", "started_at", "finished_at")
    inlines = [MetricInline]


@admin.register(Metric)
class MetricAdmin(admin.ModelAdmin):
    list_display = ("training_run", "name", "value")
    list_filter = ("name",)
