"""Direcciones del flujo de reserva."""

from django.urls import path

from .views import cancel_view, detail, pending_list, seats

urlpatterns = [
    path("pending/", pending_list, name="booking-pending-list"),
    path("trips/<int:trip_id>/seats/", seats, name="booking-seats"),
    path("purchases/<int:pk>/", detail, name="booking-detail"),
    path("purchases/<int:pk>/cancel/", cancel_view, name="booking-cancel"),
]
