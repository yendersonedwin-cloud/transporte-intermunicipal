"""Comprueba cruces, permisos y búsqueda del viaje."""

from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.accounts.models import User
from apps.routes.models import Bus, Driver, Route, Trip
from apps.routes.services import save_trip

pytestmark = pytest.mark.django_db


@pytest.fixture
def setup_trip():
    """Programa un viaje de prueba desde Pamplona hasta Cúcuta."""
    admin = User.objects.create_user("admin@example.com", is_staff=True)
    route = Route.objects.create(origin="Pamplona", destination="Cúcuta", duration_minutes=120)
    bus = Bus.objects.create(plate="ABC123", model="Demo", capacity=20)
    driver = Driver.objects.create(name="Ana", document="001", license_number="123", phone="000")
    start = timezone.now() + timedelta(days=3)
    data = dict(
        route=route,
        bus=bus,
        driver=driver,
        departure=start,
        arrival=start + timedelta(hours=2),
        price=35000,
    )
    return admin, data, save_trip(admin, Trip(**data))


@pytest.mark.parametrize("resource", ["bus", "driver"])
def test_overlap(setup_trip, resource):
    """Rechaza el cruce aunque el otro recurso esté disponible."""
    admin, data, _ = setup_trip
    if resource == "bus":
        data["driver"] = Driver.objects.create(name="Leo", document="002")
    else:
        data["bus"] = Bus.objects.create(plate="BCD234", capacity=10)
    with pytest.raises(ValidationError, match="horario"):
        save_trip(admin, Trip(**data))


def test_back_to_back(setup_trip):
    """Acepta una salida en el instante de llegada del viaje anterior."""
    admin, data, trip = setup_trip
    data.update(departure=trip.arrival, arrival=trip.arrival + timedelta(hours=2))
    save_trip(admin, Trip(**data))
    assert Trip.objects.count() == 2


def test_search(client, setup_trip):
    """Filtra la web y la API con la fecha local del despacho."""
    _, _, trip = setup_trip
    params = dict(origin="pamplona", destination="Cúcuta", date=timezone.localdate(trip.departure))
    assert b"35000" in client.get("/", params).content
    assert client.get("/api/v1/trips/", params).json()["count"] == 1
    assert client.get("/api/v1/trips/", {"origin": "Bogotá"}).json()["count"] == 0
    assert client.get("/api/v1/trips/", {"date": "bad"}).status_code == 400


def test_panel_permissions(client, setup_trip):
    """Solo el personal autorizado puede ver y modificar los despachos."""
    admin, _, trip = setup_trip
    customer = User.objects.create_user("cliente@example.com")
    client.force_login(customer)
    assert client.post(f"/dispatch/trips/{trip.pk}/delete/").status_code == 302
    assert Trip.objects.filter(pk=trip.pk).exists()
    client.force_login(admin)
    assert client.get("/dispatch/").status_code == 200
    assert client.get(f"/dispatch/trips/{trip.pk}/").status_code == 200


def test_panel_create(client, setup_trip):
    """Un despacho creado en el panel aparece en la consulta pública."""
    admin, data, trip = setup_trip
    client.force_login(admin)
    params = {field: data[field].pk for field in ("route", "bus", "driver")}
    params.update(
        departure=timezone.localtime(trip.arrival).strftime("%Y-%m-%d %H:%M:%S"),
        arrival=timezone.localtime(trip.arrival + timedelta(hours=3)).strftime("%Y-%m-%d %H:%M:%S"),
        price=45000,
    )
    # Evita truncar el instante de llegada al escribirlo en el formulario.
    params["departure"] = timezone.localtime(trip.arrival + timedelta(minutes=1)).strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    assert client.post("/dispatch/trips/new/", params).status_code == 302
    assert client.get("/api/v1/trips/").json()["count"] == 2
