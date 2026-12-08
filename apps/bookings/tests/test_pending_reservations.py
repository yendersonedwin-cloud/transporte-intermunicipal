"""Reservas pendientes: vigencia original, privacidad y enlaces hacia el pago."""

from datetime import timedelta
from unittest.mock import patch

import pytest
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.accounts.models import User
from apps.payments.models import Payment
from apps.routes.models import Bus, Driver, Route, Trip

from ..models import PurchaseStatus, SeatReservation, SeatStatus
from ..services import SeatConflict, reserve

pytestmark = pytest.mark.django_db


@pytest.fixture
def trip():
    """Prepara una salida vigente con veinte sillas."""
    now = timezone.now()
    return Trip.objects.create(
        route=Route.objects.create(origin="Pamplona", destination="Cúcuta", duration_minutes=120),
        bus=Bus.objects.create(plate="PEN123", capacity=20),
        driver=Driver.objects.create(name="Carlos"),
        departure=now + timedelta(days=1),
        arrival=now + timedelta(days=1, hours=2),
        price=35000,
    )


@pytest.fixture
def owner():
    """Identifica al titular de la reserva."""
    return User.objects.create_user("titular@example.com")


@pytest.fixture
def other():
    """Identifica a otro cliente que compite por la misma silla."""
    return User.objects.create_user("otro@example.com")


def passenger(number):
    """Asocia una identidad ficticia con documento numérico a la silla."""
    return dict(
        number=number,
        name=f"Pasajero {number}",
        document_type="CITIZEN_ID",
        document=str(1000 + number),
    )


def test_pending_list_keeps_original_expiry_and_is_private(client, owner, other, trip):
    """Salir y volver desde el menú muestra la misma reserva con su vencimiento original."""
    purchase = reserve(owner, trip.pk, [passenger(3)])
    original = purchase.expires_at
    ttl = original - purchase.created_at
    assert timedelta(minutes=9, seconds=59) <= ttl <= timedelta(minutes=10)

    client.force_login(owner)
    assert client.get(reverse("booking-pending-list")).status_code == 200
    client.get(reverse("trip-search"))  # el cliente sale a Buscar viajes
    returned = client.get(reverse("booking-pending-list"))
    assert [item["purchase"].pk for item in returned.context["items"]] == [purchase.pk]
    assert returned.context["items"][0]["purchase"].expires_at == original
    assert 0 < returned.context["items"][0]["seconds"] <= 600

    listed = client.get("/api/v1/purchases/pending/").json()
    assert parse_datetime(listed[0]["expires_at"]) == original
    detail = client.get(f"/api/v1/purchases/{purchase.pk}/").json()
    assert parse_datetime(detail["expires_at"]) == original
    assert 0 < detail["remaining_seconds"] <= 600

    client.force_login(other)
    assert client.get(reverse("booking-pending-list")).context["items"] == []
    assert client.get("/api/v1/purchases/pending/").json() == []
    assert client.get(f"/api/v1/purchases/{purchase.pk}/").status_code == 404


def test_pending_page_links_to_payment_and_cancel(client, owner, trip):
    """La tarjeta usa el contrato acordado: payment-checkout con el id de la reserva."""
    purchase = reserve(owner, trip.pk, [passenger(2)])
    client.force_login(owner)
    html = client.get(reverse("booking-pending-list")).content.decode()
    assert f'href="{reverse("payment-checkout", args=[purchase.pk])}"' in html
    assert f'action="{reverse("booking-cancel", args=[purchase.pk])}"' in html
    assert "Continuar al pago" in html
    assert "Cancelar reserva" in html


def test_pending_requires_login(client):
    """Las vistas de reservas pendientes exigen una sesión activa."""
    response = client.get(reverse("booking-pending-list"))
    assert response.status_code == 302
    assert "/accounts/login" in response["Location"]
    assert client.get("/api/v1/purchases/pending/").status_code in (401, 403)


def test_pending_seat_blocks_other_buyer_until_cancelled(client, owner, other, trip):
    """Mientras sigue pendiente nadie más toma la silla; al cancelar queda libre."""
    purchase = reserve(owner, trip.pk, [passenger(7)])
    with pytest.raises(SeatConflict):
        reserve(other, trip.pk, [passenger(7)])

    client.force_login(owner)
    client.post(reverse("booking-cancel", args=[purchase.pk]))
    assert SeatReservation.objects.get(purchase=purchase).status == SeatStatus.RELEASED
    assert reserve(other, trip.pk, [passenger(7)]).seats.get().number == 7


def test_expired_reservation_leaves_pending_list_and_frees_seat(client, owner, other, trip):
    """Al vencer el plazo la reserva sale de la lista y otra persona puede tomar la silla."""
    now = timezone.now()
    with patch("apps.bookings.services.timezone.now", return_value=now):
        purchase = reserve(owner, trip.pk, [passenger(4)])
    client.force_login(owner)
    with patch("apps.bookings.services.timezone.now", return_value=purchase.expires_at):
        assert client.get(reverse("booking-pending-list")).context["items"] == []
        taken = reserve(other, trip.pk, [passenger(4)])
    purchase.refresh_from_db()
    assert purchase.status == PurchaseStatus.EXPIRED
    assert taken.seats.get().number == 4


def test_cancel_twice_and_confirmed_are_rejected(client, owner, trip):
    """Cancelar de nuevo o cancelar una compra confirmada no altera el estado."""
    first = reserve(owner, trip.pk, [passenger(5)])
    client.force_login(owner)
    url = reverse("booking-cancel", args=[first.pk])
    assert client.post(url).status_code == 302
    assert client.post(url).status_code == 302  # mensaje de error y regreso a la lista
    assert client.post(f"/api/v1/purchases/{first.pk}/cancel/").status_code == 409
    first.refresh_from_db()
    assert first.status == PurchaseStatus.CANCELLED

    second = reserve(owner, trip.pk, [passenger(6)])
    second.status = PurchaseStatus.CONFIRMED
    second.save(update_fields=["status"])
    second.seats.update(status=SeatStatus.SOLD)
    assert client.post(f"/api/v1/purchases/{second.pk}/cancel/").status_code == 409
    second.refresh_from_db()
    assert second.status == PurchaseStatus.CONFIRMED
    assert second.seats.get().status == SeatStatus.SOLD


def test_cancel_redirect_ignores_external_next(client, owner, trip):
    """El parámetro next solo acepta direcciones del mismo sitio."""
    purchase = reserve(owner, trip.pk, [passenger(8)])
    client.force_login(owner)
    response = client.post(
        reverse("booking-cancel", args=[purchase.pk]), {"next": "https://evil.example/"}
    )
    assert response["Location"] == reverse("booking-pending-list")

    other_purchase = reserve(owner, trip.pk, [passenger(9)])
    local = reverse("booking-detail", args=[other_purchase.pk])
    response = client.post(reverse("booking-cancel", args=[other_purchase.pk]), {"next": local})
    assert response["Location"] == local


def test_cancelled_reservation_cannot_be_paid_from_old_link(client, owner, trip):
    """El enlace de pago anterior no cobra una reserva cancelada (contrato con Rol P)."""
    purchase = reserve(owner, trip.pk, [passenger(10)])
    client.force_login(owner)
    client.post(reverse("booking-cancel", args=[purchase.pk]))
    response = client.post(reverse("payment-checkout", args=[purchase.pk]), {"method": "CARD"})
    assert response.status_code == 200  # no redirige a Mis tiquetes
    assert not Payment.objects.exists()
    purchase.refresh_from_db()
    assert purchase.status == PurchaseStatus.CANCELLED
