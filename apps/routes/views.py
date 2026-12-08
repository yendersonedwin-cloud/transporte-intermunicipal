"""Consulta web de las salidas programadas."""

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import ValidationError
from django.db.models import Count, Min
from django.db.models.deletion import ProtectedError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST

from .forms import DISPATCH_FORMS, ScheduleDaysForm
from .models import Bus, Driver, Route, Trip, TripSchedule, format_duration
from .selectors import TripFilter, upcoming_trips
from .services import generate_trips_from_schedule, save_trip

CATALOG = {
    "routes": Route,
    "buses": Bus,
    "drivers": Driver,
    "schedules": TripSchedule,
    "trips": Trip,
}


def search(request):
    """Presenta los horarios que cumplen los filtros válidos."""
    upcoming = upcoming_trips()
    filters = TripFilter(request.GET, queryset=upcoming)
    valid = filters.is_valid()
    routes = list(
        upcoming.order_by()
        .values("route__origin", "route__destination")
        .distinct()
        .order_by("route__origin", "route__destination")
    )
    featured = [
        {**row, "duration_display": format_duration(row["route__duration_minutes"])}
        for row in (
            upcoming.order_by()
            .values("route__origin", "route__destination", "route__duration_minutes")
            .annotate(price=Min("price"), departures=Count("pk"))
            .order_by("-departures", "route__origin", "route__destination")[:3]
        )
    ]
    return render(
        request,
        "routes/search.html",
        {
            "form": filters.form,
            "trips": filters.qs if valid else [],
            "cities": sorted(
                {r[key] for r in routes for key in ("route__origin", "route__destination")}
            ),
            "quick_routes": routes[:4],
            "featured_routes": featured,
            "today": timezone.localdate(),
            "searched": any(request.GET.get(key) for key in ("origin", "destination", "date")),
        },
    )


@staff_member_required(login_url="accounts:login")
def dispatch_board(request):
    """Reúne los catálogos y los despachos para el personal autorizado."""
    return render(
        request,
        "routes/board.html",
        {
            "groups": [
                (key, model._meta.verbose_name_plural, model.objects.all().order_by("pk"))
                for key, model in CATALOG.items()
            ]
        },
    )


@staff_member_required(login_url="accounts:login")
def edit_record(request, kind, pk=None):
    """Presenta errores del formulario y del servicio en la misma pantalla."""
    model = CATALOG.get(kind)
    form_class = DISPATCH_FORMS.get(kind)
    if model is None or form_class is None:
        raise Http404
    record = get_object_or_404(model, pk=pk) if pk else model()
    form = form_class(request.POST if request.method == "POST" else None, instance=record)
    if form.is_valid():
        try:
            if model is Trip:
                save_trip(request.user, form.save(commit=False))
            else:
                form.save()
        except ValidationError as error:
            form.add_error(None, error.messages)
        else:
            return redirect(f"{redirect('dispatch-board').url}#{kind}")
    context = {"form": form, "label": model._meta.verbose_name, "kind": kind}
    if kind in ("trips", "schedules"):
        context["route_durations"] = {
            str(route.pk): route.duration_minutes for route in Route.objects.all()
        }
    if kind == "trips":
        context["base_schedules"] = {
            str(s.pk): {
                "route": str(s.route_id),
                "bus": str(s.bus_id),
                "driver": str(s.driver_id),
                "departure_time": s.departure_time.strftime("%H:%M"),
                "arrival_time": s.arrival_time.strftime("%H:%M"),
                "price": str(s.price),
            }
            for s in TripSchedule.objects.filter(active=True).order_by("pk")
        }
    return render(request, "routes/edit.html", context)


@staff_member_required(login_url="accounts:login")
def assign_schedule_days(request, pk):
    """Asocia uno o varios días programados sobre un horario diario base."""
    schedule = get_object_or_404(
        TripSchedule.objects.select_related("route", "bus", "driver"), pk=pk
    )
    form = ScheduleDaysForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        try:
            created = generate_trips_from_schedule(
                request.user,
                schedule,
                form.cleaned_data["start_date"],
                form.cleaned_data["resolved_end_date"],
            )
        except ValidationError as error:
            form.add_error(None, error.messages)
        else:
            messages.success(
                request,
                _("Se programaron %(count)s viaje(s) desde el horario base.")
                % {"count": len(created)},
            )
            return redirect(f"{redirect('dispatch-board').url}#trips")
    return render(
        request,
        "routes/schedule_assign.html",
        {"schedule": schedule, "form": form},
    )


@staff_member_required(login_url="accounts:login")
@require_POST
def delete_record(request, kind, pk):
    """Conserva los recursos vinculados si la base rechaza su eliminación."""
    model = CATALOG.get(kind)
    if model is None:
        raise Http404
    record = get_object_or_404(model, pk=pk)
    try:
        record.delete()
    except ProtectedError:
        messages.error(request, _("Este recurso tiene viajes asociados. Puedes desactivarlo."))
    return redirect("dispatch-board")
