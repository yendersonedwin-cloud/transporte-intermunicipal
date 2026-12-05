"""Consultas públicas de viajes vigentes y sus filtros."""

from unicodedata import combining, normalize

import django_filters
from django import forms
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .models import Route, Trip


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


def normalize_city(value):
    """Normaliza espacios, mayúsculas y marcas diacríticas de una ciudad."""
    return "".join(
        char for char in normalize("NFD", value.strip().casefold()) if not combining(char)
    )


def filter_city(queryset, name, value):
    """Encuentra nombres equivalentes en el catálogo sin depender del motor SQL."""
    field = name.removeprefix("route__")
    names = Route.objects.order_by().values_list(field, flat=True).distinct()
    matches = [city for city in names if normalize_city(city) == normalize_city(value)]
    return queryset.filter(**{f"{name}__in": matches})


class TripFilter(django_filters.FilterSet):
    """Comparte los filtros de búsqueda entre el navegador y la API."""

    origin = django_filters.CharFilter(
        field_name="route__origin", method=filter_city, label=_("Origen")
    )
    destination = django_filters.CharFilter(
        field_name="route__destination", method=filter_city, label=_("Destino")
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
