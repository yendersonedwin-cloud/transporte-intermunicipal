"""Direcciones del flujo de reserva."""

from django.urls import path

from .views import detail, seats

urlpatterns = [
    path("trips/<int:trip_id>/seats/", seats, name="booking-seats"),
    path("purchases/<int:pk>/", detail, name="booking-detail"),
]
