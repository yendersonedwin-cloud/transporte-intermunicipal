"""Pantallas de registro y cuenta del pasajero."""

import secrets
from datetime import timedelta
from hashlib import sha256
from smtplib import SMTPException

from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .forms import RegistrationForm
from .models import RegistrationInvitation, User


@require_http_methods(["GET", "POST"])
def signup(request):
    """Guarda la solicitud y envía el enlace para activar la cuenta."""
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        user = form.save(commit=False)
        user.email = user.email.strip().lower()
        try:
            validate_password(form.cleaned_data["password"], user)
        except ValidationError as error:
            form.add_error("password", error)
        else:
            user.set_password(form.cleaned_data["password"])
            token = secrets.token_urlsafe(32)
            now = timezone.now()
            RegistrationInvitation.objects.filter(expires_at__lte=now).delete()
            invitation = RegistrationInvitation.objects.create(
                email=user.email,
                profile={
                    field: getattr(user, field)
                    for field in ("name", "document", "document_type", "phone", "password")
                },
                token_hash=sha256(token.encode()).hexdigest(),
                expires_at=now + timedelta(minutes=30),
            )
            url = request.build_absolute_uri(reverse("accounts:verify", args=[token]))
            try:
                send_mail(
                    "Activa tu cuenta de Vía Andina",
                    f"Si completaste el formulario, abre este enlace para activar tu cuenta. "
                    f"Vence en 30 minutos.\n\n{url}\n\n"
                    "Si no solicitaste este registro, ignora el mensaje.",
                    None,
                    [user.email],
                )
            except (OSError, SMTPException):
                invitation.delete()
                form.add_error(None, "No pudimos enviar el correo. Inténtalo nuevamente.")
            else:
                return redirect("accounts:verification_sent")
    return render(request, "accounts/form.html", {"form": form, "screen": "signup"})


@require_http_methods(["GET"])
@transaction.atomic
def verify_registration(request, token):
    """Activa únicamente los datos asociados a este enlace."""
    invitation = (
        RegistrationInvitation.objects.select_for_update()
        .filter(token_hash=sha256(token.encode()).hexdigest(), expires_at__gt=timezone.now())
        .first()
    )
    if invitation and invitation.profile:
        try:
            with transaction.atomic():
                User.objects.create(email=invitation.email, **invitation.profile)
        except IntegrityError:
            if not User.objects.filter(email__iexact=invitation.email).exists():
                raise
        else:
            invitation.delete()
            return render(request, "accounts/registration_email.html", {"activated": True})
    return render(request, "accounts/registration_email.html", status=410)


@login_required
def home(request):
    """Muestra al titular la cuenta asociada a su sesión."""
    return render(request, "accounts/home.html")
