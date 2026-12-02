"""Pantallas para seleccionar sillas, identificar pasajeros y ver la reserva."""

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_http_methods

from apps.routes.selectors import upcoming_trips

from .forms import PassengerForm
from .selectors import own_purchase, seat_map
from .services import SeatConflict, refresh_trip, reserve


@login_required
@require_http_methods(["GET", "POST"])
def seats(request, trip_id):
    """Muestra el plano y valida otra vez las sillas al confirmar los datos."""
    get_object_or_404(upcoming_trips(), pk=trip_id)
    trip = refresh_trip(trip_id)
    layout = seat_map(trip)
    context = {"trip": trip, "layout": layout}
    if request.method == "POST":
        raw = request.POST.getlist("seat")
        available = {s["number"] for s in layout if s["status"] == "FREE"}
        if not 1 <= len(raw) <= 5 or any(
            not n.isascii() or not n.isdecimal() or len(n) > 6 for n in raw
        ):
            context["error"] = _("Elige entre una y cinco sillas.")
        else:
            numbers = [int(n) for n in raw]
            if len(set(numbers)) != len(numbers) or not set(numbers) <= available:
                context["error"] = _(
                    "Una silla ya no está libre o la selección es inválida. Elige de nuevo."
                )
            else:
                confirm = request.POST.get("step") == "reserve"
                rows = [
                    (n, PassengerForm(request.POST if confirm else None, prefix=f"seat-{n}"))
                    for n in numbers
                ]
                if confirm and all([form.is_valid() for _, form in rows]):
                    try:
                        purchase = reserve(
                            request.user,
                            trip.pk,
                            [dict(number=n, **form.cleaned_data) for n, form in rows],
                        )
                    except SeatConflict as error:
                        context.update(error=error.messages[0], layout=seat_map(trip))
                    except ValidationError as error:
                        context["error"] = " ".join(error.messages)
                    else:
                        return redirect("booking-detail", pk=purchase.pk)
                else:
                    return render(
                        request,
                        "bookings/passengers.html",
                        dict(trip=trip, rows=rows, total=trip.price * len(rows)),
                    )
    context["full"] = all(seat["status"] != "FREE" for seat in context["layout"])
    return render(request, "bookings/seats.html", context)


@login_required
def detail(request, pk):
    """Muestra al titular el plazo que informa el servidor."""
    purchase = own_purchase(request.user, pk)
    seconds = max(0, int((purchase.expires_at - timezone.now()).total_seconds()))
    return render(request, "bookings/detail.html", {"purchase": purchase, "seconds": seconds})
