"""Lecturas de disponibilidad y compras con acceso por titular."""

from django.shortcuts import get_object_or_404
from django.utils import timezone

from .models import Purchase, PurchaseStatus, SeatReservation, SeatStatus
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


def refresh_owner_pending(owner) -> None:
    """Actualiza las reservas pendientes vencidas del titular antes de listarlas."""
    now = timezone.now()
    trip_ids = list(
        Purchase.objects.filter(
            owner=owner,
            status=PurchaseStatus.PENDING,
            expires_at__lte=now,
        )
        .order_by("trip_id")
        .values_list("trip_id", flat=True)
        .distinct()
    )
    for trip_id in trip_ids:
        refresh_trip(trip_id)


def pending_purchases(owner):
    """Devuelve las reservas pendientes vigentes del titular ordenadas por vencimiento."""
    refresh_owner_pending(owner)
    return (
        Purchase.objects.filter(
            owner=owner,
            status=PurchaseStatus.PENDING,
            expires_at__gt=timezone.now(),
        )
        .select_related("trip__route", "trip__bus")
        .prefetch_related("seats__passenger")
        .order_by("expires_at", "pk")
    )
