"""Маршруты раздела машинного обучения (полная реализация — этапы 4, 5)."""
from django.urls import path

from core.views import stub

app_name = "ml"

urlpatterns = [
    path("datasets/", stub, name="dataset_upload"),
    path("train/", stub, name="train"),
    path("models/", stub, name="model_list"),
    path("metrics/", stub, name="metrics"),
]
