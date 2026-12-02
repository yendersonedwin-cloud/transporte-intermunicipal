"""Operaciones administrativas del despacho."""

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils.translation import gettext_lazy as _

from .models import Bus, Driver, Route, Trip


def lock_resources(trip: Trip) -> None:
    """Serializa los despachos simultáneos antes de evaluar sus horarios."""
    for model, key in ((Route, trip.route_id), (Bus, trip.bus_id), (Driver, trip.driver_id)):
        if key:
            model.objects.select_for_update().filter(pk=key).first()


@transaction.atomic
def save_trip(actor, trip: Trip) -> Trip:
    """Guarda un despacho validado en una sola transacción.

    Args:
        actor: Usuario con rol administrativo.
        trip: Viaje nuevo o modificado.

    Returns:
        Despacho persistido.

    Raises:
        PermissionDenied: El usuario carece de acceso administrativo.
        ValidationError: El horario o los recursos son incompatibles.
    """
    if not (actor.is_authenticated and actor.is_active and actor.is_staff):
        raise PermissionDenied(_("Solo un administrador puede programar viajes."))
    lock_resources(trip)
    trip.full_clean()
    trip.save()
    return trip
