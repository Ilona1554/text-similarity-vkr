"""Регистрация моделей сравнения в стандартной админке."""
from django.contrib import admin

from similarity.models import Comparison, MatchFragment


class MatchFragmentInline(admin.TabularInline):
    model = MatchFragment
    extra = 0
    readonly_fields = ("similarity",)


@admin.register(Comparison)
class ComparisonAdmin(admin.ModelAdmin):
    list_display = ("__str__", "owner", "mode", "verdict", "probability", "created_at")
    list_filter = ("mode", "verdict", "created_at")
    search_fields = ("left_title", "right_title", "left_text", "right_text")
    readonly_fields = ("scores", "probability", "duration_ms", "created_at")
    inlines = [MatchFragmentInline]
    date_hierarchy = "created_at"


@admin.register(MatchFragment)
class MatchFragmentAdmin(admin.ModelAdmin):
    list_display = ("comparison", "left_start", "left_end", "right_start", "right_end", "similarity")
    list_filter = ("similarity",)
