"""Comprobantes únicos para el pago y las devoluciones de una compra."""

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from apps.bookings.models import Purchase, SeatReservation


class PaymentMethod(models.TextChoices):
    """Medios aceptados por la pasarela de demostración."""

    CARD = "CARD", _("Tarjeta")
    PSE = "PSE", _("PSE")


class Payment(models.Model):
    """Registra el resultado de cada intento de pago de la compra."""

    purchase = models.ForeignKey(
        Purchase, related_name="payments", on_delete=models.PROTECT, verbose_name=_("compra")
    )
    method = models.CharField(_("medio de pago"), max_length=8, choices=PaymentMethod)
    amount = models.DecimalField(_("monto"), max_digits=13, decimal_places=2)
    reference = models.CharField(_("referencia"), max_length=80, unique=True)
    approved = models.BooleanField(_("aprobado"))
    created_at = models.DateTimeField(_("fecha de pago"), auto_now_add=True)

    class Meta:
        """Garantiza un único pago aprobado por reserva incluso ante reintentos."""

        constraints = [
            models.UniqueConstraint(
                fields=["purchase"],
                condition=Q(approved=True),
                name="payments_single_approved_payment",
            )
        ]


class Ticket(models.Model):
    """Tiquete individual emitido contra una reserva pagada."""

    reservation = models.OneToOneField(
        SeatReservation, on_delete=models.PROTECT, verbose_name=_("reserva")
    )
    issued_at = models.DateTimeField(_("fecha de emisión"), auto_now_add=True)


class Cancellation(models.Model):
    """Guarda la decisión del titular y el porcentaje aplicado al tiquete."""

    ticket = models.OneToOneField(Ticket, on_delete=models.PROTECT, verbose_name=_("tiquete"))
    requested_at = models.DateTimeField(_("fecha de solicitud"))
    reason = models.CharField(_("motivo"), max_length=200, blank=True)
    percentage = models.PositiveSmallIntegerField(_("porcentaje aplicado"))


class Refund(models.Model):
    """Comprobante de la devolución asociada a una sola cancelación."""

    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, verbose_name=_("pago"))
    cancellation = models.OneToOneField(
        Cancellation, on_delete=models.PROTECT, verbose_name=_("cancelación")
    )
    amount = models.DecimalField(_("monto"), max_digits=13, decimal_places=2)
    reference = models.CharField(_("referencia"), max_length=80, unique=True)
