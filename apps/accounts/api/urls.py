"""Puntos de acceso con tokens para clientes de la API."""

from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from ..limits import limit_attempts

urlpatterns = [
    path("token/", limit_attempts("login", 10)(TokenObtainPairView.as_view()), name="token"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
]
