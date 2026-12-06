"""Маршруты служебных разделов."""
from django.urls import path

from core import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("admin-panel/", views.admin_dashboard, name="admin_dashboard"),
    path("admin-panel/feedback/", views.feedback_list, name="feedback_list"),
    path("admin-panel/feedback/<int:pk>/", views.feedback_detail, name="feedback_detail"),
    path("help/", views.help_page, name="help"),
    path("feedback/", views.feedback, name="feedback"),
    path("feedback/my/", views.my_feedback, name="my_feedback"),
    path("health/", views.health, name="health"),
]
