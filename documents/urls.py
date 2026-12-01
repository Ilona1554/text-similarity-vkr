"""Маршруты раздела документов (полная реализация — этап 5)."""
from django.urls import path

from core.views import stub

app_name = "documents"

urlpatterns = [
    path("", stub, name="list"),
    path("upload/", stub, name="upload"),
    path("<int:pk>/", stub, name="detail"),
]
