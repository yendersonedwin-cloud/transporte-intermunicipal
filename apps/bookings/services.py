"""Operaciones transaccionales de reserva y vencimiento."""

from datetime import timedelta

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.routes.models import Trip

from .models import Passenger, Purchase, PurchaseStatus, SeatReservation, SeatStatus


class SeatConflict(ValidationError):
    """Indica que la disponibilidad cambió durante la selección."""


def expire_locked(trip: Trip, now) -> None:
    """Libera compras vencidas mientras el llamador conserva el bloqueo del viaje."""
    ids = list(
        Purchase.objects.filter(
            trip=trip, status=PurchaseStatus.PENDING, expires_at__lte=now
        ).values_list("pk", flat=True)
    )
    if ids:
        SeatReservation.objects.filter(purchase_id__in=ids, status=SeatStatus.HELD).update(
            status=SeatStatus.RELEASED
        )
        Purchase.objects.filter(pk__in=ids).update(status=PurchaseStatus.EXPIRED)


@transaction.atomic
def refresh_trip(trip_id: int) -> Trip:
    """Actualiza vencimientos antes de consultar el mapa o la compra.

    Args:
        trip_id: Viaje que se desea consultar.

    Returns:
        Viaje con los datos de la ruta y del vehículo.
    """
    trip = (
        Trip.objects.select_related("bus", "route").select_for_update(of=("self",)).get(pk=trip_id)
    )
    expire_locked(trip, timezone.now())
    return trip


@transaction.atomic
def reserve(owner, trip_id: int, passengers: list[dict]) -> Purchase:
    """Reserva todas las sillas juntas y congela el precio en el servidor.

    Args:
        owner: Titular autenticado.
        trip_id: Identificador del viaje.
        passengers: Entre uno y cinco registros con identidad y silla.

    Returns:
        Compra pendiente en la que todas las sillas comparten vencimiento.

    Raises:
        PermissionDenied: El titular carece de una sesión activa.
        ValidationError: La lista o los datos del viaje son inválidos.
        SeatConflict: Otro comprador ya ocupa una de las sillas.
    """
    if not owner.is_authenticated or not owner.is_active:
        raise PermissionDenied
    trip = Trip.objects.select_for_update().select_related("route", "bus", "driver").get(pk=trip_id)
    now = timezone.now()
    if (
        trip.cancelled
        or trip.departure <= now
        or not all((trip.route.active, trip.bus.active, trip.driver.active))
    ):
        raise ValidationError(_("El viaje ya no está disponible."))
    numbers = [p["number"] for p in passengers]
    if not 1 <= len(numbers) <= 5 or len(numbers) != len(set(numbers)):
        raise ValidationError(_("Elige entre una y cinco sillas diferentes."))
    if any(type(n) is not int or not 1 <= n <= trip.bus.capacity for n in numbers):
        raise ValidationError(_("Una de las sillas no pertenece al bus."))
    expire_locked(trip, now)
    conflicts = list(
        SeatReservation.objects.filter(
            trip=trip, number__in=numbers, status__in=[SeatStatus.HELD, SeatStatus.SOLD]
        ).values_list("number", flat=True)
    )
    if conflicts:
        raise SeatConflict(
            _("Sillas sin disponibilidad: %(numbers)s. Elige otra silla.")
            % {"numbers": ", ".join(map(str, sorted(conflicts)))}
        )
    purchase = Purchase.objects.create(
        owner=owner,
        trip=trip,
        total=trip.price * len(numbers),
        expires_at=min(trip.departure, now + timedelta(minutes=settings.RESERVATION_TTL_MINUTES)),
    )
    for data in passengers:
        passenger = Passenger(**{key: data[key] for key in ("name", "document_type", "document")})
        passenger.full_clean()
        passenger.save()
        SeatReservation.objects.create(
            trip=trip,
            purchase=purchase,
            passenger=passenger,
            number=data["number"],
            price=trip.price,
        )
    return purchase
