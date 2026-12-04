"""Маршруты REST API."""
from django.urls import path

from similarity import api

app_name = "api"

urlpatterns = [
    path("compare/", api.compare_api, name="compare"),
    path("search/", api.search_api, name="search"),
]
