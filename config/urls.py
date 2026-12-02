"""Rutas de administración y comprobación del proceso web."""

from django.contrib import admin
from django.urls import include, path

from apps.core.views import health

urlpatterns = [
    path("", include("apps.routes.urls")),
    path("api/v1/", include("apps.routes.api.urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("api/v1/auth/", include("apps.accounts.api.urls")),
    path("admin/", admin.site.urls),
    path("health/", health, name="health"),
]
