"""Маршруты раздела машинного обучения."""
from django.urls import path

from ml import views

app_name = "ml"

urlpatterns = [
    path("datasets/", views.dataset_list, name="dataset_list"),
    path("datasets/upload/", views.dataset_upload, name="dataset_upload"),
    path("train/", views.train, name="train"),
    path("runs/<int:pk>/status/", views.run_status, name="run_status"),
    path("models/", views.model_list, name="model_list"),
    path("models/<int:pk>/activate/", views.model_activate, name="model_activate"),
    path("models/upload/", views.model_upload, name="model_upload"),
    path("metrics/", views.metrics, name="metrics"),
]
