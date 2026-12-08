"""R1 — Preparar los casos y el viaje ficticio."""

from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.routes.models import Bus, Driver, Trip
from apps.routes.services import save_trip

from .r_scenario import BUS_CAPACITY, ROUTE_DESTINATION, ROUTE_ORIGIN, TRIP_PRICE

pytestmark = [pytest.mark.django_db, pytest.mark.r1]


def test_r1_example_data(r1):
    """Deja listos dos clientes, un administrador y el viaje Pamplona–Cúcuta."""
    trip = r1["trip"]
    assert not r1["client_a"].is_staff
    assert not r1["client_b"].is_staff
    assert r1["admin"].is_staff
    assert r1["client_a"].email != r1["client_b"].email
    assert trip.route.origin == ROUTE_ORIGIN
    assert trip.route.destination == ROUTE_DESTINATION
    assert trip.bus.capacity == BUS_CAPACITY
    assert trip.price == TRIP_PRICE
    assert trip.departure > timezone.now()
    assert trip.departure < trip.arrival


@pytest.mark.parametrize("resource", ["bus", "driver"])
def test_r1_overlap_rejected(r1, resource):
    """Prueba por separado un cruce de bus y uno de conductor."""
    trip = r1["trip"]
    admin = r1["admin"]
    data = dict(
        route=r1["route"],
        bus=r1["bus"],
        driver=r1["driver"],
        departure=trip.departure + timedelta(minutes=30),
        arrival=trip.arrival + timedelta(minutes=30),
        price=TRIP_PRICE,
    )
    if resource == "bus":
        data["driver"] = Driver.objects.create(
            name="Conductor suplente",
            document="900000102",
            license_number="C2-00000102",
            phone="3200000002",
        )
    else:
        data["bus"] = Bus.objects.create(
            plate="R1VA021",
            model="Marcopolo R1b",
            capacity=BUS_CAPACITY,
        )
    with pytest.raises(ValidationError, match="horario"):
        save_trip(admin, Trip(**data))
    assert Trip.objects.count() == 1


def test_r1_back_to_back_departure_is_accepted(r1):
    """Una salida justo al finalizar el viaje anterior se admite."""
    trip = r1["trip"]
    following = save_trip(
        r1["admin"],
        Trip(
            route=r1["route"],
            bus=r1["bus"],
            driver=r1["driver"],
            departure=trip.arrival,
            arrival=trip.arrival + timedelta(hours=2),
            price=TRIP_PRICE,
        ),
    )
    assert following.pk != trip.pk
    assert Trip.objects.count() == 2
    assert following.departure == trip.arrival
