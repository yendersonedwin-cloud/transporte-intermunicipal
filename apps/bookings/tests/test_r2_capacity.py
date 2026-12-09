"""R2 — Probar capacidad, cantidad y concurrencia."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.core.exceptions import ValidationError
from django.db import close_old_connections, connection, connections

from apps.bookings.models import Purchase, SeatReservation, SeatStatus
from apps.bookings.services import SeatConflict, reserve

from .r_scenario import TRIP_PRICE, passenger

pytestmark = [pytest.mark.django_db, pytest.mark.r2]


@pytest.mark.parametrize("count", [1, 5])
def test_r2_reserve_one_and_five_passengers(r1, count):
    """Reserva para 1 y 5 pasajeros y comprueba total y silla de cada uno."""
    numbers = list(range(1, count + 1))
    purchase = reserve(r1["client_a"], r1["trip"].pk, [passenger(n) for n in numbers])
    assert purchase.seats.count() == count
    assert purchase.total == count * TRIP_PRICE
    for number in numbers:
        seat = purchase.seats.get(number=number)
        assert seat.passenger.document == f"1000{number:03d}"
        assert seat.passenger.name == f"Pasajero {number}"
        assert seat.status == SeatStatus.HELD
        assert seat.price == TRIP_PRICE


def test_r2_rejects_six_passengers(r1):
    """Intenta 6 pasajeros y no crea compra."""
    with pytest.raises(ValidationError):
        reserve(r1["client_a"], r1["trip"].pk, [passenger(n) for n in range(1, 7)])
    assert not Purchase.objects.exists()


def test_r2_full_trip_rejects_extra_seat(r1):
    """Llena las 20 sillas en grupos de cinco e impide una ocupación extra."""
    owner = r1["client_a"]
    trip_id = r1["trip"].pk
    for start in (1, 6, 11, 16):
        reserve(owner, trip_id, [passenger(n) for n in range(start, start + 5)])
    assert SeatReservation.objects.filter(status=SeatStatus.HELD).count() == 20
    with pytest.raises(SeatConflict):
        reserve(r1["client_b"], trip_id, [passenger(1)])
    assert Purchase.objects.count() == 4


@pytest.mark.django_db(transaction=True)
def test_r2_concurrent_clients_same_seat(r1):
    """Dos solicitudes simultáneas de clientes distintos por la misma silla."""
    if connection.vendor != "postgresql":
        pytest.skip(
            "Omite la concurrencia: se necesita TEST_DATABASE_URL con PostgreSQL "
            "y bloqueos de fila. Entregar el resultado a B cuando exista esa base."
        )
    trip_id = r1["trip"].pk
    buyers = [r1["client_a"], r1["client_b"]]
    gate = Barrier(2)
    outcomes = {}

    def attempt(buyer):
        """Abre una conexión independiente y espera al segundo comprador."""
        close_old_connections()
        try:
            gate.wait(timeout=10)
            purchase = reserve(buyer, trip_id, [passenger(5)])
            outcomes[buyer.email] = purchase.pk
            return "ok"
        except SeatConflict:
            outcomes[buyer.email] = "conflict"
            return "conflict"
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = sorted(pool.map(attempt, buyers))
    assert results == ["conflict", "ok"]
    winner = next(email for email, value in outcomes.items() if value != "conflict")
    assert SeatReservation.objects.filter(number=5, status=SeatStatus.HELD).count() == 1
    held = SeatReservation.objects.get(number=5, status=SeatStatus.HELD)
    assert held.purchase.owner.email == winner
    assert Purchase.objects.filter(status="PENDING").count() == 1
