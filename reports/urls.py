"""Маршруты раздела отчётов."""
from django.urls import path

from reports import views

app_name = "reports"

urlpatterns = [
    path("", views.report_list, name="list"),
    path("create/<int:pk>/", views.report_create, name="create"),
    path("<int:pk>/download/", views.report_download, name="download"),
]
