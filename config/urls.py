"""Rutas de administración y comprobación del proceso web."""

from django.contrib import admin
from django.urls import include, path

from apps.core.views import health

urlpatterns = [
    path("payments/", include("apps.payments.urls")),
    path("api/v1/", include("apps.payments.api.urls")),
    path("bookings/", include("apps.bookings.urls")),
    path("api/v1/", include("apps.bookings.api.urls")),
    path("", include("apps.routes.urls")),
    path("api/v1/", include("apps.routes.api.urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("api/v1/auth/", include("apps.accounts.api.urls")),
    path("admin/", admin.site.urls),
    path("health/", health, name="health"),
]
