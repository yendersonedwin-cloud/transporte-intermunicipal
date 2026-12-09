"""API de operaciones autenticadas sobre tiquetes propios."""

from django.shortcuts import get_object_or_404
from django.urls import path
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from rest_framework.decorators import api_view
from rest_framework.response import Response

from ..forms import CancelForm, PayForm
from ..selectors import own_tickets
from ..services import PaymentError, cancel, pay, refund_quote


@api_view(["POST"])
def payment(request, pk):
    """Procesa el pago simulado de una compra del usuario."""
    form = PayForm(request.data)
    if not form.is_valid():
        return Response({"detail": form.errors}, status=400)
    try:
        result = pay(
            request.user,
            pk,
            form.cleaned_data["method"],
            attempt_id=form.cleaned_data["attempt_id"],
        )
    except PaymentError as error:
        return Response({"detail": str(error)}, status=error.status)
    if not result.approved:
        return Response({"detail": _("Pago rechazado."), "reference": result.reference}, status=402)
    return Response({"reference": result.reference, "approved": True, "amount": str(result.amount)})


@api_view(["GET"])
def tickets(request):
    """Consulta los comprobantes emitidos a nombre de los pasajeros del titular."""
    return Response(
        [
            {
                "id": t.pk,
                "purchase": t.reservation.purchase_id,
                "passenger": t.reservation.passenger.name,
                "seat": t.reservation.number,
                "price": str(t.reservation.price),
                "cancelled": hasattr(t, "cancellation"),
            }
            for t in own_tickets(request.user)
        ]
    )


@api_view(["GET", "POST"])
def cancellation(request, pk):
    """Cotiza o confirma la devolución de un tiquete individual."""
    ticket = get_object_or_404(own_tickets(request.user), pk=pk)
    try:
        if request.method == "GET":
            if hasattr(ticket, "cancellation"):
                return Response({"detail": _("Este tiquete ya está cancelado.")}, status=409)
            pct, amount = refund_quote(
                ticket.reservation.price, ticket.reservation.trip.departure, timezone.now()
            )
            return Response({"percentage": pct, "amount": str(amount)})
        form = CancelForm(request.data)
        if not form.is_valid():
            return Response({"detail": form.errors}, status=400)
        record = cancel(
            request.user, pk, form.cleaned_data["reason"], form.cleaned_data["percentage"]
        )
        return Response(
            {
                "id": record.pk,
                "percentage": record.percentage,
                "amount": str(record.refund.amount) if hasattr(record, "refund") else "0.00",
            }
        )
    except PaymentError as error:
        return Response({"detail": str(error)}, status=error.status)


urlpatterns = [
    path("purchases/<int:pk>/payment/", payment),
    path("tickets/", tickets),
    path("tickets/<int:pk>/cancellation/", cancellation),
]
