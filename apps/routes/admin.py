"""Edición administrativa de catálogos y programación de viajes."""

from django import forms
from django.contrib import admin

from .models import Bus, Driver, Route, Trip
from .services import lock_resources, save_trip

admin.site.register([Route, Bus, Driver])


class DispatchForm(forms.ModelForm):
    """Coordina la validación del formulario dentro de la transacción del admin."""

    class Meta:
        """Campos editables del viaje."""

        model = Trip
        fields = "__all__"

    def clean(self):
        """Adquiere los bloqueos antes de la validación de cruce del modelo."""
        data = super().clean()
        if all(data.get(key) for key in ("route", "bus", "driver")):
            lock_resources(Trip(route=data["route"], bus=data["bus"], driver=data["driver"]))
        return data


@admin.register(Trip)
class TripAdmin(admin.ModelAdmin):
    """Presenta recursos y horarios de cada salida."""

    form = DispatchForm
    list_display = ("route", "departure", "arrival", "bus", "driver", "price", "cancelled")
    list_filter = ("cancelled", "route")
    list_select_related = ("route", "bus", "driver")

    def save_model(self, request, obj, form, change):
        """Encomienda la escritura al servicio de programación."""
        save_trip(request.user, obj)
