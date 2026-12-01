"""Маршруты раздела сравнения текстов."""
from django.urls import path

from similarity import views

app_name = "similarity"

urlpatterns = [
    path("compare/", views.compare, name="compare"),
    path("result/<int:pk>/", views.result, name="result"),
    path("search/", views.search, name="search"),
    path("history/", views.history, name="history"),
]
