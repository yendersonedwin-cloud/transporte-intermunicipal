"""Pruebas de pago, emisión única y devolución por pasajero."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier
from unittest.mock import Mock, patch
from uuid import uuid4

import pytest
from django.db import close_old_connections, connection, connections
from django.utils import timezone

from apps.accounts.models import User
from apps.bookings.models import SeatStatus
from apps.bookings.services import reserve
from apps.payments.models import Payment, Refund, Ticket
from apps.payments.services import PaymentError, ReservationExpired, cancel, pay, refund_quote
from apps.routes.models import Bus, Driver, Route, Trip

pytestmark = pytest.mark.django_db


@pytest.fixture
def purchase():
    """Prepara una compra de dos pasajeros con derecho al reembolso mayor."""
    now = timezone.now()
    trip = Trip.objects.create(
        bus=Bus.objects.create(plate="ABC123", capacity=20),
        driver=Driver.objects.create(name="Carlos"),
        route=Route.objects.create(origin="Pamplona", destination="Cúcuta", duration_minutes=120),
        price=35000,
        departure=now + timedelta(days=2),
        arrival=now + timedelta(days=2, hours=2),
    )
    owner = User.objects.create_user("ana@example.com")
    return reserve(
        owner,
        trip.pk,
        [
            dict(number=n, name=name, document_type="CITIZEN_ID", document=str(n))
            for n, name in [(5, "Ana"), (6, "Luis")]
        ],
    )


def test_web_flow(client, purchase):
    """Completa el pago en el navegador y cancela solo el tiquete de Luis."""
    client.force_login(purchase.owner)
    checkout = f"/payments/purchases/{purchase.pk}/"
    assert "Continuar al pago" in client.get(f"/bookings/purchases/{purchase.pk}/").content.decode()
    assert client.get(checkout).status_code == 200
    response = client.post(checkout, {"method": "PSE"}, follow=True)
    assert "Mis tiquetes" in response.content.decode()
    client.post(checkout, {"method": "PSE"})
    assert Ticket.objects.count() == 2 and Payment.objects.count() == 1
    ticket = Ticket.objects.get(reservation__number=6)
    url = f"/payments/tickets/{ticket.pk}/cancel/"
    assert client.get(url).context["amount"] == 31500
    client.post(url, {"percentage": 90, "reason": "Cambio de planes"}, follow=True)
    assert Refund.objects.get().amount == 31500
    assert purchase.seats.get(number=6).status == SeatStatus.RELEASED
    assert purchase.seats.get(number=5).status == SeatStatus.SOLD
    assert (
        client.post(f"/api/v1/tickets/{ticket.pk}/cancellation/", {"percentage": 90}).status_code
        == 409
    )


def test_rejection(client, purchase, settings):
    """Un pago rechazado conserva la reserva hasta su vencimiento original."""
    settings.FAKE_REJECT_METHODS = ["CARD"]
    client.force_login(purchase.owner)
    original_expiration = purchase.expires_at

    response = client.post(
        f"/api/v1/purchases/{purchase.pk}/payment/",
        {"method": "CARD"},
    )

    assert response.status_code == 402

    purchase.refresh_from_db()
    assert purchase.status == "PENDING"
    assert purchase.expires_at == original_expiration
    assert purchase.seats.filter(status=SeatStatus.HELD).count() == 2
    assert not Ticket.objects.exists()


def test_retry_after_rejection(purchase, settings):
    """Permite reintentar el pago dentro del plazo original de la reserva."""
    settings.FAKE_REJECT_METHODS = ["CARD"]
    original_expiration = purchase.expires_at
    first_attempt_at = original_expiration - timedelta(minutes=8)
    retry_at = original_expiration - timedelta(minutes=2)

    with patch("apps.payments.services.timezone.now", return_value=first_attempt_at):
        rejected = pay(purchase.owner, purchase.pk, "CARD")

    assert rejected.approved is False
    purchase.refresh_from_db()
    assert purchase.status == "PENDING"
    assert purchase.expires_at == original_expiration
    assert purchase.seats.filter(status=SeatStatus.HELD).count() == 2
    assert not Ticket.objects.exists()

    with patch("apps.payments.services.timezone.now", return_value=retry_at):
        approved = pay(purchase.owner, purchase.pk, "PSE")

    assert approved.approved is True
    assert approved.method == "PSE"
    purchase.refresh_from_db()
    assert purchase.status == "CONFIRMED"
    assert purchase.expires_at == original_expiration
    assert purchase.seats.filter(status=SeatStatus.SOLD).count() == 2
    assert Payment.objects.filter(purchase=purchase, approved=True).count() == 1
    assert Ticket.objects.filter(reservation__purchase=purchase).count() == 2


def test_expired(client, purchase):
    """Una reserva vencida no puede generar un tiquete."""
    client.force_login(purchase.owner)
    with patch("apps.payments.services.timezone.now", return_value=purchase.expires_at):
        assert (
            client.post(f"/api/v1/purchases/{purchase.pk}/payment/", {"method": "PSE"}).status_code
            == 410
        )
    purchase.refresh_from_db()
    assert (
        purchase.status == "EXPIRED"
        and not Payment.objects.exists()
        and not Ticket.objects.exists()
    )


@pytest.mark.parametrize(
    "seconds,pct,amount",
    [(86401, 90, "31500.00"), (86400, 50, "17500.00"), (7200, 50, "17500.00"), (7199, 0, "0.00")],
)
def test_refund_boundaries(seconds, pct, amount):
    """Incluye exactamente las veinticuatro y las dos horas en la franja intermedia."""
    now = timezone.now()
    assert refund_quote(Decimal("35000"), now + timedelta(seconds=seconds), now) == (
        pct,
        Decimal(amount),
    )


def test_departed():
    """Impide cancelar al llegar la hora de salida."""
    now = timezone.now()
    with pytest.raises(PaymentError):
        refund_quote(Decimal("35000"), now, now)


def test_owner_only(client, purchase):
    """Bloquea el pago, la consulta y la cancelación por otro comprador."""
    pay(purchase.owner, purchase.pk, "CARD")
    ticket = Ticket.objects.first()
    client.force_login(User.objects.create_user("otro@example.com"))
    assert client.get("/api/v1/tickets/").json() == []
    assert (
        client.post(f"/api/v1/purchases/{purchase.pk}/payment/", {"method": "PSE"}).status_code
        == 404
    )
    assert (
        client.post(f"/api/v1/tickets/{ticket.pk}/cancellation/", {"percentage": 90}).status_code
        == 404
    )


def test_short_notice(purchase):
    """Al cancelar cerca de la salida se libera la silla sin tramitar una devolución."""
    pay(purchase.owner, purchase.pk, "CARD")
    ticket = Ticket.objects.first()
    with patch(
        "apps.payments.services.timezone.now",
        return_value=purchase.trip.departure - timedelta(hours=1),
    ):
        with pytest.raises(PaymentError):
            cancel(purchase.owner, ticket.pk, "", 50)
        record = cancel(purchase.owner, ticket.pk, "", 0)
    assert record.percentage == 0 and not Refund.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_double_payment(purchase):
    """Dos confirmaciones concurrentes emiten un único juego de tiquetes."""
    if connection.vendor != "postgresql":
        pytest.skip("Requiere bloqueos de fila de PostgreSQL")
    gate = Barrier(2)
    owner = purchase.owner

    def attempt(_):
        """Sincroniza dos conexiones independientes."""
        close_old_connections()
        try:
            gate.wait(timeout=10)
            return pay(owner, purchase.pk, "CARD").pk
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert len(set(pool.map(attempt, range(2)))) == 1
    assert Ticket.objects.count() == 2 and Payment.objects.count() == 1


def test_duplicate_rejected_attempt(purchase, settings):
    """Reutiliza el resultado cuando se vuelve a enviar el mismo intento."""
    settings.FAKE_REJECT_METHODS = ["CARD"]
    attempt_id = uuid4()

    first = pay(purchase.owner, purchase.pk, "CARD", attempt_id=attempt_id)
    repeated = pay(purchase.owner, purchase.pk, "CARD", attempt_id=attempt_id)

    assert first.approved is False
    assert repeated.pk == first.pk
    assert Payment.objects.filter(purchase=purchase).count() == 1


def test_web_retry_after_rejection(client, purchase, settings):
    """Muestra el rechazo y permite reintentar desde el formulario web."""
    settings.FAKE_REJECT_METHODS = ["CARD"]
    client.force_login(purchase.owner)
    checkout = f"/payments/purchases/{purchase.pk}/"
    original_expiration = purchase.expires_at

    page = client.get(checkout)
    first_attempt = str(page.context["form"]["attempt_id"].value())
    card_data = {"method": "CARD", "attempt_id": first_attempt}

    rejected = client.post(checkout, card_data)

    assert rejected.status_code == 200
    assert "El pago fue rechazado" in rejected.content.decode()
    purchase.refresh_from_db()
    assert purchase.expires_at == original_expiration
    assert purchase.seats.filter(status=SeatStatus.HELD).count() == 2

    client.post(checkout, card_data)
    assert Payment.objects.filter(purchase=purchase).count() == 1

    retry_attempt = str(rejected.context["form"]["attempt_id"].value())
    assert retry_attempt != first_attempt

    approved = client.post(
        checkout,
        {"method": "PSE", "attempt_id": retry_attempt},
        follow=True,
    )

    assert "Mis tiquetes" in approved.content.decode()
    assert Payment.objects.filter(purchase=purchase, approved=True).count() == 1
    assert Ticket.objects.filter(reservation__purchase=purchase).count() == 2


def test_web_retry_at_expiration(client, purchase, settings):
    """Impide pagar desde un formulario abierto cuando termina el plazo."""
    settings.FAKE_REJECT_METHODS = ["CARD"]
    client.force_login(purchase.owner)
    checkout = f"/payments/purchases/{purchase.pk}/"

    page = client.get(checkout)
    first_attempt = str(page.context["form"]["attempt_id"].value())
    rejected = client.post(
        checkout,
        {"method": "CARD", "attempt_id": first_attempt},
    )
    assert "El pago fue rechazado" in rejected.content.decode()

    retry_attempt = str(rejected.context["form"]["attempt_id"].value())
    with patch("apps.payments.services.timezone.now", return_value=purchase.expires_at):
        response = client.post(
            checkout,
            {"method": "PSE", "attempt_id": retry_attempt},
        )

    assert "Tu reserva venció" in response.content.decode()
    purchase.refresh_from_db()
    assert purchase.status == "EXPIRED"
    assert purchase.seats.filter(status=SeatStatus.RELEASED).count() == 2
    assert Payment.objects.filter(purchase=purchase, approved=False).count() == 1
    assert not Payment.objects.filter(purchase=purchase, approved=True).exists()
    assert not Ticket.objects.filter(reservation__purchase=purchase).exists()


def test_api_reuses_rejected_attempt(client, purchase, settings):
    """Devuelve la misma referencia si la solicitud se envía dos veces."""
    settings.FAKE_REJECT_METHODS = ["CARD"]
    client.force_login(purchase.owner)
    url = f"/api/v1/purchases/{purchase.pk}/payment/"
    payload = {"method": "CARD", "attempt_id": str(uuid4())}

    first = client.post(url, payload)
    repeated = client.post(url, payload)

    assert first.status_code == repeated.status_code == 402
    assert first.json()["reference"] == repeated.json()["reference"]
    assert Payment.objects.filter(purchase=purchase).count() == 1
    assert not Ticket.objects.filter(reservation__purchase=purchase).exists()


def test_expiry_before_gateway_call(purchase):
    """Evita solicitar un cobro cuando vence el plazo antes de la autorización."""
    gateway = Mock()
    before = purchase.expires_at - timedelta(seconds=1)
    with patch("apps.payments.services.timezone.now", side_effect=[before, purchase.expires_at]):
        with pytest.raises(ReservationExpired):
            pay(purchase.owner, purchase.pk, "PSE", gateway)
    gateway.authorize.assert_not_called()
    purchase.refresh_from_db()
    assert purchase.status == "EXPIRED"
    assert purchase.seats.filter(status=SeatStatus.RELEASED).count() == 2
