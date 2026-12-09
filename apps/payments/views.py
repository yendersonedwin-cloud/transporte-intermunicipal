"""Pantallas de pago simulado, tiquetes personales y cancelación."""

from uuid import uuid4

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from apps.bookings.selectors import own_purchase

from .forms import CancelForm, PayForm
from .selectors import own_tickets
from .services import PaymentError, cancel, pay, refund_quote


@login_required
@require_http_methods(["GET", "POST"])
def checkout(request, pk):
    """Permite al titular pagar o consultar el resultado del intento."""
    purchase = own_purchase(request.user, pk)
    payment_rejected = False

    if request.method == "POST":
        form = PayForm(request.POST)
        if form.is_valid():
            try:
                payment = pay(
                    request.user,
                    pk,
                    form.cleaned_data["method"],
                    attempt_id=form.cleaned_data["attempt_id"],
                )
            except PaymentError as error:
                form.add_error(None, str(error))
                purchase.refresh_from_db()
            else:
                if payment.approved:
                    return redirect("payment-tickets")

                payment_rejected = True
                purchase.refresh_from_db()
                form = PayForm(initial={"attempt_id": uuid4()})
    else:
        form = PayForm(initial={"attempt_id": uuid4()})

    return render(
        request,
        "payments/checkout.html",
        {"purchase": purchase, "form": form, "payment_rejected": payment_rejected},
    )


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
