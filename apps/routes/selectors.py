"""Consultas públicas de viajes vigentes y sus filtros."""

import django_filters
from django import forms
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .models import Trip


def upcoming_trips():
    """Obtiene salidas futuras con recursos activos en orden cronológico."""
    return (
        Trip.objects.select_related("route", "bus")
        .filter(
            cancelled=False,
            route__active=True,
            bus__active=True,
            driver__active=True,
            departure__gt=timezone.now(),
        )
        .order_by("departure", "pk")
    )


class TripFilter(django_filters.FilterSet):
    """Comparte los filtros de búsqueda entre el navegador y la API."""

    origin = django_filters.CharFilter(
        field_name="route__origin", lookup_expr="iexact", label=_("Origen")
    )
    destination = django_filters.CharFilter(
        field_name="route__destination", lookup_expr="iexact", label=_("Destino")
    )
    date = django_filters.DateFilter(
        field_name="departure",
        lookup_expr="date",
        label=_("Fecha de salida"),
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
        input_formats=["%Y-%m-%d"],
    )

    class Meta:
        """Restringe la búsqueda pública a campos del itinerario."""

        model = Trip
        fields = ("origin", "destination", "date")
