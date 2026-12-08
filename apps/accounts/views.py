"""Pantallas de registro y cuenta del pasajero."""

import secrets
from datetime import timedelta
from hashlib import sha256
from smtplib import SMTPException

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .forms import RegistrationEmailForm, RegistrationForm
from .models import RegistrationInvitation, User
from .services import register_customer


@require_http_methods(["GET", "POST"])
def signup(request):
    """Envía un enlace temporal antes de solicitar los datos personales."""
    form = RegistrationEmailForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        email = form.cleaned_data["email"].strip().lower()
        if not User.objects.filter(email__iexact=email).exists():
            token = secrets.token_urlsafe(32)
            now = timezone.now()
            RegistrationInvitation.objects.filter(expires_at__lte=now).delete()
            invitation = RegistrationInvitation.objects.create(
                email=email,
                token_hash=sha256(token.encode()).hexdigest(),
                expires_at=now + timedelta(minutes=30),
            )
            url = request.build_absolute_uri(reverse("accounts:verify", args=[token]))
            try:
                send_mail(
                    "Verifica tu correo en Vía Andina",
                    f"Abre el enlace para verificar tu correo y crear tu cuenta. "
                    f"El enlace vence en 30 minutos.\n\n{url}\n\n"
                    "Si no solicitaste este registro, puedes ignorar el mensaje.",
                    None,
                    [email],
                )
            except (OSError, SMTPException):
                invitation.delete()
                form.add_error(None, "No pudimos enviar el correo. Inténtalo nuevamente.")
                return render(request, "accounts/registration_email.html", {"form": form})
        return redirect("accounts:verification_sent")
    return render(request, "accounts/registration_email.html", {"form": form})


@require_http_methods(["GET", "POST"])
@transaction.atomic
def verify_registration(request, token):
    """Permite crear una sola cuenta con el correo confirmado en el enlace."""
    invitations = RegistrationInvitation.objects
    if request.method == "POST":
        invitations = invitations.select_for_update()
    invitation = invitations.filter(
        token_hash=sha256(token.encode()).hexdigest(), expires_at__gt=timezone.now()
    ).first()
    if not invitation or User.objects.filter(email__iexact=invitation.email).exists():
        return render(request, "accounts/registration_email.html", {"expired": True}, status=410)
    form = RegistrationForm(
        request.POST if request.method == "POST" else None, initial={"email": invitation.email}
    )
    form.fields["email"].disabled = True
    if form.is_valid():
        data = form.cleaned_data.copy()
        data.pop("confirmation")
        try:
            register_customer(**data)
        except ValidationError as error:
            form.add_error(None, error.messages)
        else:
            invitation.delete()
            return redirect("accounts:login")
    return render(request, "accounts/form.html", {"form": form, "screen": "signup"})


@login_required
def home(request):
    """Muestra al titular la cuenta asociada a su sesión."""
    return render(request, "accounts/home.html")
