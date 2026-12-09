"""Entrada pública para buscar viajes."""

from django.urls import path

from .views import (
    assign_schedule_days,
    delete_record,
    dispatch_board,
    edit_record,
    search,
)

urlpatterns = [
    path("", search, name="trip-search"),
    path("dispatch/", dispatch_board, name="dispatch-board"),
    path(
        "dispatch/schedules/<int:pk>/assign/",
        assign_schedule_days,
        name="dispatch-schedule-assign",
    ),
    path("dispatch/<str:kind>/new/", edit_record, name="dispatch-create"),
    path("dispatch/<str:kind>/<int:pk>/", edit_record, name="dispatch-edit"),
    path("dispatch/<str:kind>/<int:pk>/delete/", delete_record, name="dispatch-delete"),
]
