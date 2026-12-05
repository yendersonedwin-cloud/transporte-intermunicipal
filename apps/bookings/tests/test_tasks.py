"""Pruebas de la automatización de reservas vencidas."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import User
from apps.bookings.models import PurchaseStatus, SeatStatus
from apps.bookings.services import reserve
from apps.bookings.tasks import expire_pending_reservations
from apps.payments.services import pay
from apps.routes.models import Bus, Driver, Route, Trip

pytestmark = pytest.mark.django_db


@pytest.fixture
def trip():
    """Crea un viaje futuro para las pruebas de reservas."""
    now = timezone.now()

    return Trip.objects.create(
        route=Route.objects.create(
            origin="Pamplona",
            destination="Cúcuta",
            duration_minutes=120,
        ),
        bus=Bus.objects.create(
            plate="TST123",
            capacity=20,
        ),
        driver=Driver.objects.create(
            name="Conductor de prueba",
        ),
        departure=now + timedelta(days=1),
        arrival=now + timedelta(days=1, hours=2),
        price=35000,
    )


@pytest.fixture
def owner():
    """Crea el comprador utilizado en las pruebas."""
    return User.objects.create_user("test@example.com")


def create_reservation(owner, trip, number=5):
    """Crea una reserva mediante el servicio de negocio."""
    return reserve(
        owner,
        trip.pk,
        [
            {
                "number": number,
                "name": "Pasajero de prueba",
                "document_type": "CITIZEN_ID",
                "document": str(100 + number),
            }
        ],
    )


def mark_as_due(purchase):
    """Establece un vencimiento anterior al momento actual."""
    purchase.expires_at = timezone.now() - timedelta(minutes=1)
    purchase.save(update_fields=["expires_at"])


def test_expired_reservation_is_released(owner, trip):
    """Libera una reserva vencida sin consultar el mapa."""
    purchase = create_reservation(owner, trip)
    mark_as_due(purchase)

    expire_pending_reservations()

    purchase.refresh_from_db()

    assert purchase.status == PurchaseStatus.EXPIRED
    assert purchase.seats.get().status == SeatStatus.RELEASED


def test_active_reservation_is_preserved(owner, trip):
    """Conserva una reserva que todavía está vigente."""
    purchase = create_reservation(owner, trip)

    expire_pending_reservations()

    purchase.refresh_from_db()

    assert purchase.status == PurchaseStatus.PENDING
    assert purchase.seats.get().status == SeatStatus.HELD


def test_paid_reservation_is_preserved(owner, trip):
    """No libera las sillas de una compra pagada."""
    purchase = create_reservation(owner, trip)

    pay(owner, purchase.pk, "PSE")
    mark_as_due(purchase)

    expire_pending_reservations()

    purchase.refresh_from_db()

    assert purchase.status == PurchaseStatus.CONFIRMED
    assert purchase.seats.get().status == SeatStatus.SOLD


def test_expiration_is_idempotent(owner, trip):
    """Ejecutar la tarea varias veces conserva el resultado."""
    purchase = create_reservation(owner, trip)
    mark_as_due(purchase)

    expire_pending_reservations()
    expire_pending_reservations()

    purchase.refresh_from_db()

    assert purchase.status == PurchaseStatus.EXPIRED
    assert purchase.seats.count() == 1
    assert purchase.seats.get().status == SeatStatus.RELEASED


def test_multiple_trips_are_processed(owner, trip):
    """Procesa reservas vencidas de diferentes viajes."""
    second_trip = Trip.objects.create(
        route=trip.route,
        bus=trip.bus,
        driver=trip.driver,
        departure=trip.departure + timedelta(days=1),
        arrival=trip.arrival + timedelta(days=1),
        price=35000,
    )

    first = create_reservation(owner, trip)
    second = create_reservation(owner, second_trip)

    mark_as_due(first)
    mark_as_due(second)

    expire_pending_reservations()

    for purchase in (first, second):
        purchase.refresh_from_db()

        assert purchase.status == PurchaseStatus.EXPIRED
        assert purchase.seats.get().status == SeatStatus.RELEASED
