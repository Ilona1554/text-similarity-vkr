"""Маршруты служебных разделов."""
from django.urls import path

from core import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("admin-panel/", views.admin_dashboard, name="admin_dashboard"),
    path("help/", views.help_page, name="help"),
    path("feedback/", views.feedback, name="feedback"),
    path("health/", views.health, name="health"),
]
