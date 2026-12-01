"""Маршруты раздела отчётов (полная реализация — этап 5)."""
from django.urls import path

from core.views import stub

app_name = "reports"

urlpatterns = [
    path("", stub, name="list"),
]
