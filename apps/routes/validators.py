"""Reglas de asignación de bus y conductor."""

from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from .models import Bus, Driver, Route, Trip


def validate_dispatch(trip: Trip) -> None:
    """Exige recursos activos y sin viajes que se crucen con el intervalo."""
    if trip.cancelled or not (trip.departure and trip.arrival):
        return
    if trip.arrival <= trip.departure:
        raise ValidationError({"arrival": _("La llegada debe ser posterior a la salida.")})
    for model, key in ((Route, trip.route_id), (Bus, trip.bus_id), (Driver, trip.driver_id)):
        if key and model.objects.filter(pk=key, active=False).exists():
            raise ValidationError(_("La ruta, el bus y el conductor deben estar activos."))
    conflicts = Trip.objects.filter(
        cancelled=False, departure__lt=trip.arrival, arrival__gt=trip.departure
    ).exclude(pk=trip.pk)
    if conflicts.filter(Q(bus_id=trip.bus_id) | Q(driver_id=trip.driver_id)).exists():
        raise ValidationError(_("El bus o el conductor ya tiene un viaje en ese horario."))
