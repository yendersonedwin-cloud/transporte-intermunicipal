"""Formularios administrativos para rutas, conductores, horarios base y viajes."""

from datetime import datetime
from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core.validators import numeric_document_validator

from .models import Bus, Driver, Route, Trip, TripSchedule

TIME_INPUT_FORMATS = ["%H:%M", "%H:%M:%S"]


def _time_widget() -> forms.TimeInput:
    """Construye un selector de hora en formato simple de 24 horas."""
    return forms.TimeInput(
        format="%H:%M",
        attrs={"type": "time", "step": "60", "placeholder": "07:30"},
    )


def _date_widget() -> forms.DateInput:
    """Construye un selector de fecha ISO."""
    return forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})


class RouteForm(forms.ModelForm):
    """Captura la duración estimada de la ruta en horas."""

    duration_hours = forms.DecimalField(
        label=_("Duración estimada (horas)"),
        min_value=Decimal("0.1"),
        max_digits=6,
        decimal_places=2,
        help_text=_("Ingresa la duración aproximada en horas (por ejemplo: 2 o 2.5 para 2 h 30 min)."),
        widget=forms.NumberInput(attrs={"step": "0.25", "min": "0.1", "placeholder": "2.5"}),
    )

    class Meta:
        """Campos visibles del catálogo de rutas."""

        model = Route
        fields = ["origin", "destination", "active"]

    def __init__(self, *args, **kwargs):
        """Inicializa el campo en horas a partir de los minutos persistidos."""
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.duration_minutes:
            hours = (Decimal(self.instance.duration_minutes) / Decimal(60)).quantize(
                Decimal("0.01")
            )
            normalized = hours.normalize()
            self.fields["duration_hours"].initial = (
                int(normalized) if normalized == normalized.to_integral_value() else normalized
            )

    def clean(self):
        """Convierte las horas a minutos y valida que origen y destino difieran."""
        cleaned = super().clean()
        origin = (cleaned.get("origin") or "").strip()
        destination = (cleaned.get("destination") or "").strip()
        if origin and destination and origin.casefold() == destination.casefold():
            self.add_error("destination", _("El origen y el destino deben ser diferentes."))
        hours = cleaned.get("duration_hours")
        if hours is not None:
            self.instance.duration_minutes = max(1, int(round(hours * 60)))
        return cleaned

    def save(self, commit=True):
        """Guarda la ruta conservando la duración convertida a minutos."""
        hours = self.cleaned_data.get("duration_hours")
        if hours is not None:
            self.instance.duration_minutes = max(1, int(round(hours * 60)))
        return super().save(commit=commit)


class DriverForm(forms.ModelForm):
    """Exige documento numérico y aclara el significado de la licencia."""

    document = forms.CharField(
        label=_("Documento"),
        max_length=32,
        validators=[numeric_document_validator],
        help_text=_("Ingresa únicamente los dígitos del documento de identidad."),
        widget=forms.TextInput(
            attrs={
                "inputmode": "numeric",
                "pattern": "[0-9]+",
                "title": _("Ingresa únicamente caracteres numéricos."),
                "placeholder": "1098765432",
            }
        ),
    )
    license_number = forms.CharField(
        label=_("Número de licencia de conducción"),
        max_length=40,
        help_text=_(
            "Número y categoría de la licencia de conducción del conductor (ej. C2-12345678)."
        ),
        widget=forms.TextInput(attrs={"placeholder": "C2-12345678"}),
    )

    class Meta:
        """Campos administrables del conductor."""

        model = Driver
        fields = ["name", "document", "license_number", "phone", "active"]


class TripScheduleForm(forms.ModelForm):
    """Define un horario diario base en formato de 24 horas sin repetir fechas."""

    departure_time = forms.TimeField(
        label=_("Hora de salida (24 h)"),
        input_formats=TIME_INPUT_FORMATS,
        widget=_time_widget(),
        help_text=_("Formato de 24 horas HH:MM (por ejemplo, 07:30)."),
    )
    arrival_time = forms.TimeField(
        label=_("Hora de llegada (24 h)"),
        input_formats=TIME_INPUT_FORMATS,
        widget=_time_widget(),
        help_text=_("Formato de 24 horas HH:MM (por ejemplo, 10:30)."),
    )

    class Meta:
        """Campos del horario diario reutilizable."""

        model = TripSchedule
        fields = ["route", "bus", "driver", "departure_time", "arrival_time", "price", "active"]


class ScheduleDaysForm(forms.Form):
    """Asocia uno o varios días programados a un horario base."""

    start_date = forms.DateField(
        label=_("Fecha inicial"),
        input_formats=["%Y-%m-%d"],
        widget=_date_widget(),
    )
    end_date = forms.DateField(
        label=_("Fecha final (opcional)"),
        required=False,
        input_formats=["%Y-%m-%d"],
        widget=_date_widget(),
        help_text=_(
            "Déjala vacía para programar únicamente la fecha inicial, o indica un rango para varios días."
        ),
    )

    def clean(self):
        """Valida que el rango de fechas sea coherente y manejable."""
        cleaned = super().clean()
        start = cleaned.get("start_date")
        end = cleaned.get("end_date") or start
        if start and end:
            if end < start:
                raise ValidationError(
                    {"end_date": _("La fecha final debe ser igual o posterior a la fecha inicial.")}
                )
            if (end - start).days > 60:
                raise ValidationError(
                    {"end_date": _("Puedes programar hasta 60 días por operación.")}
                )
        cleaned["resolved_end_date"] = end
        return cleaned


class TripForm(forms.ModelForm):
    """Programa un viaje diario con una sola fecha y horas en formato 24 h (HH:MM)."""

    travel_date = forms.DateField(
        label=_("Fecha del viaje"),
        input_formats=["%Y-%m-%d"],
        widget=_date_widget(),
        help_text=_("Fecha única de operación del viaje diario."),
    )
    departure_time = forms.TimeField(
        label=_("Hora de salida (24 h)"),
        input_formats=TIME_INPUT_FORMATS,
        widget=_time_widget(),
        help_text=_("Formato 24 horas HH:MM (por ejemplo, 07:30)."),
    )
    arrival_time = forms.TimeField(
        label=_("Hora de llegada (24 h)"),
        input_formats=TIME_INPUT_FORMATS,
        widget=_time_widget(),
        help_text=_("Formato 24 horas HH:MM (por ejemplo, 10:30)."),
    )

    class Meta:
        """Campos visibles al programar o editar un viaje."""

        model = Trip
        fields = ["schedule", "route", "bus", "driver", "price", "cancelled"]

    def __init__(self, data=None, *args, **kwargs):
        """Carga fecha y horas en formato 24 h y admite el formato anterior si llega en POST."""
        if data is not None and "travel_date" not in data and "departure" in data and "arrival" in data:
            data = self._from_legacy_datetimes(data)
        super().__init__(data, *args, **kwargs)
        self.fields["schedule"].required = False
        self.fields["schedule"].help_text = _(
            "Opcional: elige un horario base para cargar ruta, vehículo, conductor, horas y tarifa."
        )
        if self.instance and self.instance.pk and self.instance.departure and self.instance.arrival:
            dep_local = timezone.localtime(self.instance.departure)
            arr_local = timezone.localtime(self.instance.arrival)
            self.fields["travel_date"].initial = dep_local.date()
            self.fields["departure_time"].initial = dep_local.time().replace(microsecond=0)
            self.fields["arrival_time"].initial = arr_local.time().replace(microsecond=0)

    @staticmethod
    def _from_legacy_datetimes(raw_data):
        """Adapta envíos con departure/arrival completos al nuevo formato diario."""
        data = raw_data.copy()
        for src, time_key, set_date in (
            ("departure", "departure_time", True),
            ("arrival", "arrival_time", False),
        ):
            value = (data.get(src) or "").strip()
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M"):
                try:
                    parsed = datetime.strptime(value, fmt)
                except ValueError:
                    continue
                if set_date:
                    data["travel_date"] = parsed.strftime("%Y-%m-%d")
                data[time_key] = parsed.strftime("%H:%M:%S")
                break
        return data

    def clean(self):
        """Combina la fecha única con las horas de 24 h en instantes con zona horaria."""
        cleaned = super().clean()
        travel_date = cleaned.get("travel_date")
        dep_time = cleaned.get("departure_time")
        arr_time = cleaned.get("arrival_time")
        if travel_date and dep_time and arr_time:
            if arr_time <= dep_time:
                self.add_error(
                    "arrival_time",
                    _("La hora de llegada debe ser posterior a la hora de salida."),
                )
            else:
                tz = timezone.get_current_timezone()
                self.instance.departure = timezone.make_aware(
                    datetime.combine(travel_date, dep_time), tz
                )
                self.instance.arrival = timezone.make_aware(
                    datetime.combine(travel_date, arr_time), tz
                )
        return cleaned


DISPATCH_FORMS = {
    "routes": RouteForm,
    "buses": forms.modelform_factory(Bus, exclude=[]),
    "drivers": DriverForm,
    "schedules": TripScheduleForm,
    "trips": TripForm,
}
