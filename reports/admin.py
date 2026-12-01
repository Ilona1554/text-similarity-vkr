"""Регистрация отчётов в стандартной админке."""
from django.contrib import admin

from reports.models import GeneratedReport


@admin.register(GeneratedReport)
class GeneratedReportAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "format", "comparison", "created_at")
    list_filter = ("format", "created_at")
    search_fields = ("title",)
