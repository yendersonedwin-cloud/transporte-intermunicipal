"""Pantallas de pago simulado, tiquetes personales y cancelación."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_http_methods

from apps.bookings.selectors import own_purchase

from .forms import CancelForm, PayForm
from .selectors import own_tickets
from .services import PaymentError, cancel, pay, refund_quote


@login_required
@require_http_methods(["GET", "POST"])
def checkout(request, pk):
    """Permite al titular pagar o reintentar el cobro mientras la reserva siga vigente."""
    purchase = own_purchase(request.user, pk)
    form = PayForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        try:
            payment = pay(request.user, pk, form.cleaned_data["method"])
        except PaymentError as error:
            form.add_error(None, str(error))
            purchase.refresh_from_db()
        else:
            if payment.approved:
                return redirect("payment-tickets")
            form.add_error(
                None,
                _(
                    "El pago fue rechazado. Tus sillas siguen apartadas hasta el vencimiento; "
                    "puedes reintentar con otro medio de pago."
                ),
            )
            purchase.refresh_from_db()
    return render(request, "payments/checkout.html", {"purchase": purchase, "form": form})


@login_required
def tickets(request):
    """Muestra tiquetes vigentes y cancelados del titular."""
    return render(request, "payments/tickets.html", {"tickets": own_tickets(request.user)})


@login_required
@require_http_methods(["GET", "POST"])
def cancellation(request, pk):
    """Muestra la cotización antes de aceptar la cancelación."""
    ticket = get_object_or_404(own_tickets(request.user), pk=pk)
    context = {"ticket": ticket}
    if hasattr(ticket, "cancellation"):
        return redirect("payment-tickets")
    try:
        percentage, amount = refund_quote(
            ticket.reservation.price, ticket.reservation.trip.departure, timezone.now()
        )
        form = CancelForm(
            request.POST if request.method == "POST" else None, initial={"percentage": percentage}
        )
        context.update(percentage=percentage, amount=amount, form=form)
        if form.is_valid():
            cancel(request.user, pk, form.cleaned_data["reason"], form.cleaned_data["percentage"])
            return redirect("payment-tickets")
    except PaymentError as error:
        context.pop("form", None)
        context["error"] = str(error)
    return render(request, "payments/cancel.html", context)
