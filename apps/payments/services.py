"""Cobro, emisión y cancelación de tiquetes."""

import logging
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID, uuid4

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.bookings.models import Purchase, PurchaseStatus, SeatStatus
from apps.bookings.services import expire_locked
from apps.routes.models import Trip

from .gateway import FakePaymentGateway, PaymentGateway
from .models import Cancellation, Payment, PaymentMethod, Refund, Ticket
from .selectors import own_tickets

logger = logging.getLogger(__name__)


class PaymentError(Exception):
    """Expone un conflicto de negocio al cliente."""

    status = 409


class ReservationExpired(PaymentError):
    """El plazo de pago ya terminó."""

    status = 410


def pay(
    owner,
    purchase_id: int,
    method: str,
    gateway: PaymentGateway | None = None,
    *,
    attempt_id: UUID | None = None,
) -> Payment:
    """Procesa una sola vez el pago y emite un tiquete por silla vigente.

    Args:
        owner: Usuario autenticado titular.
        purchase_id: Compra que contiene las sillas.
        method: Medio elegido.
        gateway: Proveedor de autorización, simulado por defecto.
        attempt_id: Identificador que se reutiliza al reenviar el mismo intento.

    Returns:
        Pago persistido, aprobado o rechazado.

    Raises:
        PaymentError: La compra no cumple las condiciones de pago.
        Http404: La compra no pertenece al titular.
    """
    if method not in PaymentMethod.values:
        raise PaymentError(_("Selecciona tarjeta o PSE."))
    original = get_object_or_404(Purchase, pk=purchase_id, owner=owner)
    with transaction.atomic():
        trip = Trip.objects.select_for_update().get(pk=original.trip_id)
        expire_locked(trip, timezone.now())
        purchase = Purchase.objects.select_for_update().get(pk=original.pk)
        existing = Payment.objects.filter(purchase=purchase, approved=True).first()
        if existing:
            return existing
        if purchase.status != PurchaseStatus.EXPIRED:
            try:
                return charge_locked(
                    purchase, trip, method, gateway or FakePaymentGateway(), attempt_id=attempt_id
                )
            except ReservationExpired:
                purchase.seats.update(status=SeatStatus.RELEASED)
                purchase.status = PurchaseStatus.EXPIRED
                purchase.save(update_fields=["status"])
    raise ReservationExpired(_("Tu reserva venció. Vuelve a elegir las sillas."))


def charge_locked(
    purchase: Purchase,
    trip: Trip,
    method: str,
    gateway: PaymentGateway,
    *,
    attempt_id: UUID | None = None,
) -> Payment:
    """Emite comprobantes y actualiza la ocupación dentro del bloqueo del viaje."""
    seats = list(purchase.seats.order_by("number"))
    if (
        purchase.status != PurchaseStatus.PENDING
        or trip.cancelled
        or not seats
        or any(seat.status != SeatStatus.HELD for seat in seats)
    ):
        raise PaymentError(_("No se puede pagar esta reserva."))
    ref = f"purchase-{purchase.pk}-{(attempt_id or uuid4()).hex}"
    previous_attempt = Payment.objects.filter(purchase=purchase, reference=ref).first()
    if previous_attempt is not None:
        return previous_attempt
    now = timezone.now()
    if purchase.expires_at <= now or trip.departure <= now:
        raise ReservationExpired(_("El plazo terminó antes de autorizar el pago."))
    approved = gateway.authorize(ref, purchase.total, method)
    if purchase.expires_at <= timezone.now() or trip.departure <= timezone.now():
        if approved and not gateway.refund(f"timeout-{purchase.pk}", ref, purchase.total):
            raise PaymentError(_("La reversión del pago está pendiente de revisión."))
        raise ReservationExpired(_("El plazo terminó antes de confirmar el pago."))
    payment = Payment.objects.create(
        purchase=purchase, amount=purchase.total, reference=ref, approved=approved, method=method
    )
    if approved:
        Ticket.objects.bulk_create([Ticket(reservation=seat) for seat in seats])
        purchase.seats.update(status=SeatStatus.SOLD)
        purchase.status = PurchaseStatus.CONFIRMED
        purchase.save(update_fields=["status"])
    logger.info(
        "payment.processed",
        extra={"event": "payment.processed", "reference": ref, "approved": approved},
    )
    return payment


def refund_quote(price: Decimal, departure, now) -> tuple[int, Decimal]:
    """Calcula la devolución por tiquete con redondeo decimal a centavos.

    Args:
        price: Precio pactado para la silla.
        departure: Salida del viaje.
        now: Instante de la solicitud.

    Returns:
        Porcentaje aplicable y monto de devolución.

    Raises:
        PaymentError: El viaje ya salió.
    """
    remaining = departure - now
    if remaining <= timedelta(0):
        raise PaymentError(_("Este viaje ya salió."))
    percentage = (
        90 if remaining > timedelta(hours=24) else 50 if remaining >= timedelta(hours=2) else 0
    )
    return percentage, (price * percentage / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@transaction.atomic
def cancel(
    owner,
    ticket_id: int,
    reason: str,
    expected_percentage: int,
    gateway: PaymentGateway | None = None,
) -> Cancellation:
    """Cancela un tiquete del titular y devuelve solo el importe que le corresponde.

    Args:
        owner: Usuario autenticado que compró el tiquete.
        ticket_id: Tiquete individual seleccionado.
        reason: Motivo opcional.
        expected_percentage: Porcentaje que el titular aceptó en la vista previa.
        gateway: Proveedor para la devolución.

    Returns:
        Cancelación registrada con la hora y el porcentaje definitivos.

    Raises:
        PaymentError: El tiquete ya se canceló, el viaje salió o el porcentaje cambió.
        Http404: El tiquete pertenece a otro comprador.
    """
    ticket = get_object_or_404(own_tickets(owner), pk=ticket_id)
    seat = ticket.reservation
    trip = Trip.objects.select_for_update().get(pk=seat.trip_id)
    if Cancellation.objects.filter(ticket=ticket).exists():
        raise PaymentError(_("Este tiquete ya está cancelado."))
    now = timezone.now()
    percentage, amount = refund_quote(seat.price, trip.departure, now)
    if percentage != expected_percentage:
        raise PaymentError(_("El porcentaje cambió. Consulta el nuevo monto antes de confirmar."))
    payment = Payment.objects.get(purchase_id=seat.purchase_id, approved=True)
    record = Cancellation.objects.create(
        ticket=ticket, requested_at=now, reason=reason, percentage=percentage
    )
    if amount:
        ref = f"cancel-{ticket.pk}"
        if not (gateway or FakePaymentGateway()).refund(ref, payment.reference, amount):
            raise PaymentError(_("La devolución no fue aprobada. El tiquete sigue vigente."))
        Refund.objects.create(payment=payment, cancellation=record, amount=amount, reference=ref)
    seat.status = SeatStatus.RELEASED
    seat.save(update_fields=["status"])
    logger.info(
        "ticket.cancelled",
        extra={"event": "ticket.cancelled", "ticket_id": ticket.pk, "percentage": percentage},
    )
    return record
