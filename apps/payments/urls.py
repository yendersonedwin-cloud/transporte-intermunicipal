"""Rutas del cliente para completar la compra y consultar sus tiquetes."""

from django.urls import path

from . import views

urlpatterns = [
    path("purchases/<int:pk>/", views.checkout, name="payment-checkout"),
    path("tickets/", views.tickets, name="payment-tickets"),
    path("tickets/<int:pk>/cancel/", views.cancellation, name="payment-cancel"),
]
