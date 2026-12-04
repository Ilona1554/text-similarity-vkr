"""Корневые маршруты проекта TextSim."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("accounts/", include("accounts.urls")),
    path("documents/", include("documents.urls")),
    path("similarity/", include("similarity.urls")),
    path("ml/", include("ml.urls")),
    path("reports/", include("reports.urls")),
    path("api/", include("similarity.api_urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
