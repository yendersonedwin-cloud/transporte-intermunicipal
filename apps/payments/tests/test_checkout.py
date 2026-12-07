"""Pruebas de pago, emisión única y devolución por pasajero."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch

import pytest
from django.db import close_old_connections, connection, connections
from django.utils import timezone

from apps.accounts.models import User
from apps.bookings.models import PurchaseStatus, SeatStatus
from apps.bookings.services import SeatConflict, cancel_reservation, reserve
from apps.payments.models import Payment, Refund, Ticket
from apps.payments.services import PaymentError, cancel, pay, refund_quote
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
    """El rechazo mantiene pendiente la reserva para reintentar antes de vencer."""
    settings.FAKE_REJECT_METHODS = ["CARD"]
    original_expiry = purchase.expires_at
    client.force_login(purchase.owner)
    assert (
        client.post(f"/api/v1/purchases/{purchase.pk}/payment/", {"method": "CARD"}).status_code
        == 402
    )
    purchase.refresh_from_db()
    assert purchase.status == PurchaseStatus.PENDING
    assert purchase.expires_at == original_expiry
    assert purchase.seats.filter(status=SeatStatus.HELD).count() == 2
    assert not Ticket.objects.exists()

    other = User.objects.create_user("otra_compradora@example.com")
    with pytest.raises(SeatConflict):
        reserve(
            other,
            purchase.trip_id,
            [{"number": 5, "name": "Otra", "document_type": "CITIZEN_ID", "document": "999"}],
        )

    assert (
        client.post(f"/api/v1/purchases/{purchase.pk}/payment/", {"method": "PSE"}).status_code
        == 200
    )
    purchase.refresh_from_db()
    assert purchase.status == PurchaseStatus.CONFIRMED
    assert purchase.seats.filter(status=SeatStatus.SOLD).count() == 2
    assert Ticket.objects.count() == 2
    assert Payment.objects.filter(purchase=purchase, approved=True).count() == 1
    # Un segundo intento tras confirmar devuelve el mismo pago sin duplicar tiquetes.
    assert (
        client.post(f"/api/v1/purchases/{purchase.pk}/payment/", {"method": "PSE"}).status_code
        == 200
    )
    assert Ticket.objects.count() == 2
    assert Payment.objects.filter(purchase=purchase, approved=True).count() == 1


def test_cancelled_and_expired_block_payment(client, purchase):
    """Una reserva cancelada o vencida impide pagar y libera las sillas para otro cliente."""
    other = User.objects.create_user("nuevo@example.com")
    client.force_login(purchase.owner)
    cancel_reservation(purchase.owner, purchase.pk)
    purchase.refresh_from_db()
    assert purchase.status == PurchaseStatus.CANCELLED
    assert purchase.seats.filter(status=SeatStatus.RELEASED).count() == 2
    assert (
        client.post(f"/api/v1/purchases/{purchase.pk}/payment/", {"method": "PSE"}).status_code
        == 409
    )
    checkout_page = client.get(f"/payments/purchases/{purchase.pk}/").content.decode()
    assert 'id="checkout-submit"' not in checkout_page
    new_purchase = reserve(
        other,
        purchase.trip_id,
        [{"number": 5, "name": "Nuevo", "document_type": "CITIZEN_ID", "document": "555"}],
    )
    assert new_purchase.status == PurchaseStatus.PENDING


def test_joint_pending_retry_and_cancel_flow(client, purchase, settings):
    """Recorre el flujo completo de rechazo, recuperación en menú, reintento y cancelación."""
    settings.FAKE_REJECT_METHODS = ["CARD"]
    other = User.objects.create_user("tercero@example.com")
    client.force_login(purchase.owner)
    original_expiry = purchase.expires_at

    # 1-2. Simular rechazo en web: sigue pendiente y las sillas siguen apartadas.
    rejected_resp = client.post(f"/payments/purchases/{purchase.pk}/", {"method": "CARD"})
    assert rejected_resp.status_code == 200
    assert "rechazado" in rejected_resp.content.decode().lower()
    purchase.refresh_from_db()
    assert purchase.status == PurchaseStatus.PENDING
    assert purchase.expires_at == original_expiry

    # 3. Salir a Buscar viajes y recuperar desde Mis reservas pendientes en el menú.
    home = client.get("/")
    assert "/bookings/pending/" in home.content.decode()
    pending = client.get("/bookings/pending/")
    pending_html = pending.content.decode()
    assert f"/payments/purchases/{purchase.pk}/" in pending_html
    assert f"/bookings/purchases/{purchase.pk}/cancel/" in pending_html
    assert "Continuar al pago" in pending_html
    assert "Cancelar reserva" in pending_html

    # 4. Completar pago antes del vencimiento: un solo pago aprobado y tiquetes emitidos.
    ok_resp = client.post(f"/payments/purchases/{purchase.pk}/", {"method": "PSE"}, follow=True)
    assert "Mis tiquetes" in ok_resp.content.decode()
    assert Payment.objects.filter(purchase=purchase, approved=True).count() == 1
    assert Ticket.objects.count() == 2

    # 5. Repetir con dos reservas nuevas: cancelar una y dejar vencer la otra.
    p_cancel = reserve(
        purchase.owner,
        purchase.trip_id,
        [{"number": 7, "name": "P7", "document_type": "CITIZEN_ID", "document": "707"}],
    )
    p_expire = reserve(
        purchase.owner,
        purchase.trip_id,
        [{"number": 8, "name": "P8", "document_type": "CITIZEN_ID", "document": "808"}],
    )
    client.post(f"/bookings/purchases/{p_cancel.pk}/cancel/")
    assert (
        client.post(f"/api/v1/purchases/{p_cancel.pk}/payment/", {"method": "PSE"}).status_code
        == 409
    )
    with patch("apps.payments.services.timezone.now", return_value=p_expire.expires_at):
        assert (
            client.post(f"/api/v1/purchases/{p_expire.pk}/payment/", {"method": "PSE"}).status_code
            == 410
        )
    # Ambas sillas quedan disponibles para otro cliente.
    taken = reserve(
        other,
        purchase.trip_id,
        [
            {"number": 7, "name": "O7", "document_type": "CITIZEN_ID", "document": "777"},
            {"number": 8, "name": "O8", "document_type": "CITIZEN_ID", "document": "888"},
        ],
    )
    assert taken.seats.count() == 2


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
