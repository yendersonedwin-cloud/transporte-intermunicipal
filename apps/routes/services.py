"""Operaciones administrativas del despacho."""

from datetime import date, datetime, timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .models import Bus, Driver, Route, Trip, TripSchedule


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


@transaction.atomic
def generate_trips_from_schedule(
    actor, schedule: TripSchedule, start_date: date, end_date: date | None = None
) -> list[Trip]:
    """Asocia uno o varios días programados a partir de un horario base.

    Args:
        actor: Usuario con rol administrativo.
        schedule: Horario diario base con ruta, vehículo, conductor y horas 24 h.
        start_date: Primera fecha a programar.
        end_date: Última fecha inclusiva; si se omite, se programa solo start_date.

    Returns:
        Lista de viajes creados en la transacción.

    Raises:
        PermissionDenied: El usuario carece de acceso administrativo.
        ValidationError: El horario está inactivo o existe conflicto en alguna fecha.
    """
    if not (actor.is_authenticated and actor.is_active and actor.is_staff):
        raise PermissionDenied(_("Solo un administrador puede programar viajes."))
    if not schedule.active:
        raise ValidationError(_("El horario base está inactivo. Actívalo antes de programar días."))
    last_date = end_date or start_date
    if last_date < start_date:
        raise ValidationError(_("La fecha final debe ser igual o posterior a la fecha inicial."))
    tz = timezone.get_current_timezone()
    created: list[Trip] = []
    current = start_date
    while current <= last_date:
        trip = Trip(
            route=schedule.route,
            bus=schedule.bus,
            driver=schedule.driver,
            schedule=schedule,
            departure=timezone.make_aware(datetime.combine(current, schedule.departure_time), tz),
            arrival=timezone.make_aware(datetime.combine(current, schedule.arrival_time), tz),
            price=schedule.price,
        )
        try:
            created.append(save_trip(actor, trip))
        except ValidationError as error:
            raise ValidationError(
                _("No se pudo programar el %(date)s: %(detail)s")
                % {"date": current.strftime("%d/%m/%Y"), "detail": " ".join(error.messages)}
            ) from None
        current += timedelta(days=1)
    return created
