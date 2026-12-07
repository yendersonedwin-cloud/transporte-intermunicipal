"""Datos del titular, los pasajeros y las sillas retenidas por viaje."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import DocumentType
from apps.core.validators import validate_document_for_type
from apps.routes.models import Trip


class PurchaseStatus(models.TextChoices):
    """Estado de la operación completa."""

    PENDING = "PENDING", _("Pendiente de pago")
    EXPIRED = "EXPIRED", _("Vencida")
    CANCELLED = "CANCELLED", _("Cancelada")
    REJECTED = "REJECTED", _("Pago rechazado")
    CONFIRMED = "CONFIRMED", _("Confirmada")


class SeatStatus(models.TextChoices):
    """Distingue una reserva temporal de una venta o liberación."""

    HELD = "HELD", _("Reservada")
    SOLD = "SOLD", _("Ocupada")
    RELEASED = "RELEASED", _("Liberada")


class Purchase(models.Model):
    """Agrupa los pasajeros de un comprador en un único viaje."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, verbose_name=_("titular")
    )
    trip = models.ForeignKey(Trip, on_delete=models.PROTECT, verbose_name=_("viaje"))
    created_at = models.DateTimeField(_("fecha de compra"), auto_now_add=True)
    expires_at = models.DateTimeField(_("vencimiento"), db_index=True)
    total = models.DecimalField(_("total"), max_digits=13, decimal_places=2)
    status = models.CharField(
        _("estado"), max_length=12, choices=PurchaseStatus, default=PurchaseStatus.PENDING
    )


class Passenger(models.Model):
    """Identidad declarada para un pasajero durante la compra."""

    name = models.CharField(_("nombre completo"), max_length=150)
    document_type = models.CharField(_("tipo de documento"), max_length=16, choices=DocumentType)
    document = models.CharField(_("número de documento"), max_length=32)

    def clean(self) -> None:
        """Valida el documento según el tipo y conserva ceros iniciales."""
        super().clean()
        if self.document and self.document_type:
            try:
                validate_document_for_type(self.document_type, self.document)
            except ValidationError as error:
                raise ValidationError({"document": error.messages}) from None


class SeatReservation(models.Model):
    """Vincula pasajero, compra, silla y tarifa pactada."""

    trip = models.ForeignKey(Trip, on_delete=models.PROTECT, verbose_name=_("viaje"))
    purchase = models.ForeignKey(
        Purchase, related_name="seats", on_delete=models.PROTECT, verbose_name=_("compra")
    )
    passenger = models.ForeignKey(Passenger, on_delete=models.PROTECT, verbose_name=_("pasajero"))
    number = models.PositiveIntegerField(_("silla"))
    price = models.DecimalField(_("tarifa pactada"), max_digits=12, decimal_places=2)
    status = models.CharField(
        _("estado"), max_length=12, choices=SeatStatus, default=SeatStatus.HELD
    )

    class Meta:
        """Impide dos ocupaciones vigentes de la misma silla."""

        constraints = [
            models.UniqueConstraint(
                fields=["trip", "number"],
                condition=Q(status__in=["HELD", "SOLD"]),
                name="bookings_active_seat",
            ),
            models.CheckConstraint(condition=Q(number__gte=1), name="bookings_positive_seat"),
        ]
