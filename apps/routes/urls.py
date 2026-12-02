"""Entrada pública para buscar viajes."""

from django.urls import path

from .views import delete_record, dispatch_board, edit_record, search

urlpatterns = [
    path("", search, name="trip-search"),
    path("dispatch/", dispatch_board, name="dispatch-board"),
    path("dispatch/<str:kind>/new/", edit_record, name="dispatch-create"),
    path("dispatch/<str:kind>/<int:pk>/", edit_record, name="dispatch-edit"),
    path("dispatch/<str:kind>/<int:pk>/delete/", delete_record, name="dispatch-delete"),
]
