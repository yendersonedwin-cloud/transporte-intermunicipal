"""Recorridos de cliente, privilegios y vigencia de la recuperación."""

from datetime import timedelta
from unittest.mock import patch
from urllib.parse import urlsplit

import pytest
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.accounts.forms import RegistrationForm
from apps.accounts.models import RegistrationInvitation, User
from apps.accounts.services import register_customer

pytestmark = pytest.mark.django_db
PASSWORD = "Demo-Transport-4567"
NEW_PASSWORD = "Example-New-658123"
PROFILE = dict(
    email="ANA@example.com",
    name="Ana Demo",
    document="101",
    document_type="CITIZEN_ID",
    phone="3000000000",
)


@pytest.fixture(autouse=True)
def clear_limits():
    """Aísla los contadores entre recorridos."""
    cache.clear()


@pytest.fixture
def customer():
    """Crea una identidad de ejemplo para las pruebas de acceso."""
    return register_customer(**PROFILE, password=PASSWORD)


def request_registration_link(client, email):
    """Recupera el enlace recibido antes de crear la cuenta."""
    response = client.post(
        reverse("accounts:signup"),
        {
            **PROFILE,
            "email": email,
            "password": PASSWORD,
            "confirmation": PASSWORD,
            "is_staff": True,
        },
    )
    assert response.url == reverse("accounts:verification_sent")
    link = next(line for line in mail.outbox[-1].body.splitlines() if line.startswith("http"))
    return urlsplit(link).path


def test_invalid_or_expired_registration_link(client):
    """Rechaza enlaces alterados o vencidos y admite solicitar otro."""
    url = request_registration_link(client, PROFILE["email"])
    assert client.get(url + "x/").status_code == 404
    assert client.get(url[:-2] + "xx/").status_code == 410
    RegistrationInvitation.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    assert client.get(url).status_code == 410
    assert not User.objects.exists()
    assert client.get(request_registration_link(client, PROFILE["email"])).status_code == 200


def test_signup_login_logout(client):
    """Recorre el registro público y comprueba que los permisos son de cliente."""
    url = request_registration_link(client, PROFILE["email"])
    assert not User.objects.exists()
    assert not client.login(username=PROFILE["email"], password=PASSWORD)
    assert client.get(url).status_code == 200
    user = User.objects.get()
    assert user.email == "ana@example.com" and not user.is_staff and user.check_password(PASSWORD)
    assert client.get(url).status_code == 410
    assert User.objects.count() == 1
    assert (
        client.post(
            reverse("accounts:login"), {"username": PROFILE["email"], "password": PASSWORD}
        ).status_code
        == 302
    )
    assert client.get(reverse("accounts:home")).status_code == 200
    assert client.get("/admin/").status_code == 302
    assert client.post(reverse("accounts:logout")).status_code == 302
    assert client.get(reverse("accounts:home")).status_code == 302


def test_reset_once(client, customer):
    """Entrega un enlace utilizable una sola vez y desactiva la contraseña anterior."""
    response = client.post(reverse("accounts:reset"), {"email": customer.email})
    assert response.url == reverse("accounts:sent")
    link = next(line for line in mail.outbox[0].body.splitlines() if line.startswith("http")).split(
        "testserver"
    )[1]
    safe_url = client.get(link).url
    assert (
        client.post(
            safe_url, {"new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD}
        ).status_code
        == 302
    )
    customer.refresh_from_db()
    assert customer.check_password(NEW_PASSWORD)
    assert not customer.check_password(PASSWORD)
    assert not client.get(link).context["validlink"]


def test_expired_token(customer, settings):
    """Rechaza un enlace después del plazo configurado."""
    settings.PASSWORD_RESET_TIMEOUT = 3600
    with patch.object(default_token_generator, "_num_seconds", side_effect=[10000, 13601]):
        token = default_token_generator.make_token(customer)
        assert not default_token_generator.check_token(customer, token)


def test_unknown_email_and_limit(client):
    """Devuelve la misma confirmación para correo desconocido y limita intentos."""
    url = reverse("accounts:reset")
    for _ in range(5):
        assert client.post(url, {"email": "unknown@example.org"}).url == reverse("accounts:sent")
    assert not mail.outbox
    assert client.post(url, {"email": "unknown@example.org"}).status_code == 429


def test_jwt_login(client, customer):
    """Obtiene credenciales de API y renueva el acceso."""
    response = client.post(reverse("token"), {"email": customer.email, "password": PASSWORD})
    assert response.status_code == 200
    assert (
        "access"
        in client.post(reverse("token-refresh"), {"refresh": response.json()["refresh"]}).json()
    )


def test_change_password(client, customer):
    """Exige la clave actual para cambiarla dentro de una sesión."""
    client.force_login(customer)
    response = client.post(
        reverse("accounts:change"),
        {"old_password": PASSWORD, "new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD},
    )
    assert response.url == reverse("accounts:home")
    customer.refresh_from_db()
    assert customer.check_password(NEW_PASSWORD)


def test_admin_pages(client):
    """Permite al administrador revisar usuarios y abrir el alta desde el panel."""
    admin = User.objects.create_superuser(**PROFILE, password=PASSWORD)
    client.force_login(admin)
    assert client.get(reverse("admin:accounts_user_add")).status_code == 200
    assert client.get(reverse("admin:accounts_user_change", args=[admin.pk])).status_code == 200


def test_signup_document_requires_digits(client):
    """El registro rechaza texto en documento y expone validación numérica en HTML."""
    url = reverse("accounts:signup")
    signup_html = client.get(url).content.decode()
    assert 'pattern="[0-9]+"' in signup_html
    assert 'inputmode="numeric"' in signup_html
    bad = {**PROFILE, "document": "No tiene", "password": PASSWORD, "confirmation": PASSWORD}
    response = client.post(url, bad)
    assert response.status_code == 200
    assert not User.objects.exists()


def test_signup_passport_accepts_alphanumeric_and_keeps_document_as_text(client):
    """Registra pasaportes alfanuméricos y conserva los ceros de documentos numéricos."""
    passport = {
        **PROFILE,
        "email": "pasaporte@example.com",
        "document_type": "PASSPORT",
        "document": "AB123456",
        "password": PASSWORD,
        "confirmation": PASSWORD,
    }
    bound_form = RegistrationForm(data={**passport, "confirmation": "no-coincide"})
    assert "pattern" not in bound_form.fields["document"].widget.attrs
    assert "inputmode" not in bound_form.fields["document"].widget.attrs
    response = client.post(reverse("accounts:signup"), passport)
    assert response.status_code == 302
    link = next(line for line in mail.outbox[-1].body.splitlines() if line.startswith("http"))
    assert client.get(urlsplit(link).path).status_code == 200
    account = User.objects.get(email=passport["email"])
    assert account.document_type == "PASSPORT"
    assert account.document == "AB123456"

    zero_padded = register_customer(
        email="ceros@example.com",
        password=PASSWORD,
        name="Cliente Ceros",
        document_type="CITIZEN_ID",
        document="00123456",
        phone="3000000000",
    )
    zero_padded.refresh_from_db()
    assert zero_padded.document == "00123456"

    with pytest.raises(ValidationError):
        register_customer(
            email="letras@example.com",
            password=PASSWORD,
            name="Cliente Inválido",
            document_type="CITIZEN_ID",
            document="AB123456",
            phone="3000000000",
        )


def test_second_link_cannot_replace_activated_password(client):
    """Cada enlace activa únicamente la solicitud que lo generó."""
    first = request_registration_link(client, PROFILE["email"])
    payload = {**PROFILE, "password": NEW_PASSWORD, "confirmation": NEW_PASSWORD}
    assert client.post(reverse("accounts:signup"), payload).status_code == 302
    second = next(line for line in mail.outbox[-1].body.splitlines() if line.startswith("http"))
    assert client.get(first).status_code == 200
    assert client.get(urlsplit(second).path).status_code == 410
    assert User.objects.get().check_password(PASSWORD)


def test_failed_delivery_allows_registration_retry(client):
    """Un envío fallido permite volver a intentar sin dejar una cuenta activa."""
    payload = {**PROFILE, "password": PASSWORD, "confirmation": PASSWORD}
    with patch("apps.accounts.views.send_mail", side_effect=OSError):
        response = client.post(reverse("accounts:signup"), payload)
    assert "No pudimos enviar el correo" in response.content.decode()
    assert not RegistrationInvitation.objects.exists()
    assert not User.objects.exists()
    assert client.get(request_registration_link(client, PROFILE["email"])).status_code == 200
