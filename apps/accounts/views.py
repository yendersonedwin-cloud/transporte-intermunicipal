"""Pantallas de registro y cuenta del pasajero."""

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .forms import RegistrationForm
from .services import register_customer


@require_http_methods(["GET", "POST"])
def signup(request):
    """Presenta errores del servicio y dirige al ingreso tras registrar al cliente."""
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        data = form.cleaned_data.copy()
        data.pop("confirmation")
        try:
            register_customer(**data)
        except ValidationError as error:
            form.add_error(None, error.messages)
        else:
            return redirect("accounts:login")
    return render(request, "accounts/form.html", {"form": form, "screen": "signup"})


@login_required
def home(request):
    """Muestra al titular la cuenta asociada a su sesión."""
    return render(request, "accounts/home.html")
