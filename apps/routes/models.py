"""Catálogo de transporte y programación de salidas."""

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.utils.translation import gettext_lazy as _

from apps.core.models import BaseModel


class Route(BaseModel):
    """Trayecto disponible para programar múltiples salidas."""

    origin = models.CharField(_("origen"), max_length=100, db_index=True)
    destination = models.CharField(_("destino"), max_length=100, db_index=True)
    duration_minutes = models.PositiveIntegerField(
        _("duración estimada en minutos"), validators=[MinValueValidator(1)]
    )
    active = models.BooleanField(_("activa"), default=True)

    class Meta:
        """Exige que cada trayecto conecte dos lugares diferentes."""

        verbose_name = _("ruta")
        constraints = [
            models.CheckConstraint(
                condition=~Q(origin=F("destination")), name="routes_distinct_cities"
            )
        ]

    def __str__(self) -> str:
        """Identifica el sentido del recorrido."""
        return f"{self.origin} → {self.destination}"


class Bus(BaseModel):
    """Vehículo que aporta la capacidad de un despacho."""

    plate = models.CharField(_("placa"), max_length=12, unique=True)
    model = models.CharField(_("modelo"), max_length=100)
    capacity = models.PositiveSmallIntegerField(_("capacidad"), validators=[MinValueValidator(1)])
    active = models.BooleanField(_("activo"), default=True)

    class Meta:
        """Mantiene una capacidad válida en la base de datos."""

        verbose_name = _("bus")
        verbose_name_plural = _("buses")
        constraints = [
            models.CheckConstraint(condition=Q(capacity__gt=0), name="routes_positive_capacity")
        ]

    def __str__(self) -> str:
        """Identifica el vehículo en el despacho."""
        return self.plate


class Driver(BaseModel):
    """Conductor asignable a un viaje."""

    name = models.CharField(_("nombre"), max_length=150)
    document = models.CharField(_("documento"), max_length=32, unique=True)
    license_number = models.CharField(_("licencia"), max_length=40)
    phone = models.CharField(_("teléfono"), max_length=32)
    active = models.BooleanField(_("activo"), default=True)

    class Meta:
        """Nombres del catálogo de personal."""

        verbose_name = _("conductor")
        verbose_name_plural = _("conductores")

    def __str__(self) -> str:
        """Muestra el nombre al seleccionar el responsable."""
        return self.name


class Trip(BaseModel):
    """Salida concreta con recursos y tarifa asignados."""

    route = models.ForeignKey(Route, on_delete=models.PROTECT, verbose_name=_("ruta"))
    bus = models.ForeignKey(Bus, on_delete=models.PROTECT, verbose_name=_("bus"))
    driver = models.ForeignKey(Driver, on_delete=models.PROTECT, verbose_name=_("conductor"))
    departure = models.DateTimeField(_("salida"), db_index=True)
    arrival = models.DateTimeField(_("llegada"))
    price = models.DecimalField(_("precio en COP"), max_digits=12, decimal_places=2)
    cancelled = models.BooleanField(_("cancelado"), default=False)

    class Meta:
        """Protege el intervalo y el valor de venta."""

        verbose_name = _("viaje")
        constraints = [
            models.CheckConstraint(
                condition=Q(arrival__gt=F("departure")), name="routes_valid_interval"
            ),
            models.CheckConstraint(condition=Q(price__gt=0), name="routes_positive_price"),
        ]

    def clean(self) -> None:
        """Valida la programación incluso al editar desde un formulario."""
        from .validators import validate_dispatch

        validate_dispatch(self)

    def __str__(self) -> str:
        """Identifica el recorrido y el instante de salida."""
        return f"{self.route} · {self.departure}"
