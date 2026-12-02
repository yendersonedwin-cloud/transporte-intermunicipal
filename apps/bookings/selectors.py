"""Lecturas de disponibilidad y compras con acceso por titular."""

from django.shortcuts import get_object_or_404

from .models import Purchase, SeatReservation, SeatStatus
from .services import refresh_trip


def seat_map(trip):
    """Devuelve la disposición del bus sin exponer datos personales."""
    occupied = dict(
        SeatReservation.objects.filter(
            trip=trip, status__in=[SeatStatus.HELD, SeatStatus.SOLD]
        ).values_list("number", "status")
    )
    return [
        {"number": n, "status": occupied.get(n, "FREE")} for n in range(1, trip.bus.capacity + 1)
    ]


def own_purchase(owner, pk: int):
    """Actualiza el vencimiento y recupera únicamente una compra del titular."""
    lookup = Purchase.objects.filter(owner=owner)
    purchase = get_object_or_404(lookup, pk=pk)
    refresh_trip(purchase.trip_id)
    return lookup.select_related("trip__route").prefetch_related("seats__passenger").get(pk=pk)
