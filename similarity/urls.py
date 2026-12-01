"""Маршруты раздела сравнения текстов (полная реализация — этапы 3, 5)."""
from django.urls import path

from core.views import stub

app_name = "similarity"

urlpatterns = [
    path("compare/", stub, name="compare"),
    path("search/", stub, name="search"),
    path("history/", stub, name="history"),
]
