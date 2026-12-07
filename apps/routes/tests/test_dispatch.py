"""Comprueba cruces, permisos y búsqueda del viaje."""

from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.accounts.models import User
from apps.routes.models import Bus, Driver, Route, Trip, TripSchedule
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


def test_route_duration_in_hours_and_board_display(client, setup_trip):
    """El formulario de ruta recibe horas y convierte a minutos en el modelo."""
    admin, _, _ = setup_trip
    client.force_login(admin)
    form_html = client.get("/dispatch/routes/new/").content.decode()
    assert "Duración estimada (horas)" in form_html
    assert "minutos" not in form_html.lower()

    response = client.post(
        "/dispatch/routes/new/",
        {
            "origin": "Pamplona",
            "destination": "Bucaramanga",
            "duration_hours": "2.5",
            "active": "on",
        },
    )
    assert response.status_code == 302
    created = Route.objects.get(destination="Bucaramanga")
    assert created.duration_minutes == 150
    assert created.duration_display == "2 h 30 min"
    board_html = client.get("/dispatch/").content.decode()
    assert "2 h 30 min" in board_html


def test_driver_numeric_document_and_license_help(client, setup_trip):
    """El formulario de conductor exige documento numérico y aclara la licencia."""
    admin, _, _ = setup_trip
    client.force_login(admin)
    form_html = client.get("/dispatch/drivers/new/").content.decode()
    assert "licencia de conducción" in form_html.lower()
    assert 'pattern="[0-9]+"' in form_html
    assert 'inputmode="numeric"' in form_html

    bad = client.post(
        "/dispatch/drivers/new/",
        {
            "name": "Carlos",
            "document": "No tiene",
            "license_number": "C2-998877",
            "phone": "3100000000",
            "active": "on",
        },
    )
    assert bad.status_code == 200
    assert not Driver.objects.filter(name="Carlos").exists()

    good = client.post(
        "/dispatch/drivers/new/",
        {
            "name": "Carlos",
            "document": "1098765432",
            "license_number": "C2-998877",
            "phone": "3100000000",
            "active": "on",
        },
    )
    assert good.status_code == 302
    assert Driver.objects.filter(document="1098765432").exists()


def test_daily_24h_trip_form_and_base_schedule(client, setup_trip):
    """Permite crear viajes con hora 24 h (HH:MM) y asociar días desde horario base."""
    admin, data, trip = setup_trip
    client.force_login(admin)
    future_day = timezone.localdate(trip.departure) + timedelta(days=2)

    trip_form_html = client.get("/dispatch/trips/new/").content.decode()
    assert "Hora de salida (24 h)" in trip_form_html
    assert "Fecha del viaje" in trip_form_html

    create_trip = client.post(
        "/dispatch/trips/new/",
        {
            "route": data["route"].pk,
            "bus": data["bus"].pk,
            "driver": data["driver"].pk,
            "travel_date": future_day.strftime("%Y-%m-%d"),
            "departure_time": "07:30",
            "arrival_time": "10:30",
            "price": "42000",
        },
    )
    assert create_trip.status_code == 302

    # Crear horario base y programar 2 días seguidos sobre él.
    schedule_resp = client.post(
        "/dispatch/schedules/new/",
        {
            "route": data["route"].pk,
            "bus": data["bus"].pk,
            "driver": data["driver"].pk,
            "departure_time": "14:00",
            "arrival_time": "16:30",
            "price": "40000",
            "active": "on",
        },
    )
    assert schedule_resp.status_code == 302
    schedule = TripSchedule.objects.get()
    assign_start = future_day + timedelta(days=1)
    assign_end = assign_start + timedelta(days=1)
    assign_resp = client.post(
        f"/dispatch/schedules/{schedule.pk}/assign/",
        {
            "start_date": assign_start.strftime("%Y-%m-%d"),
            "end_date": assign_end.strftime("%Y-%m-%d"),
        },
    )
    assert assign_resp.status_code == 302
    assert Trip.objects.filter(schedule=schedule).count() == 2

    # La tarjeta pública de un viaje diario no repite la fecha dos veces.
    day_str = future_day.strftime("%d/%m/%Y")
    search_html = client.get(
        "/",
        {
            "origin": "Pamplona",
            "destination": "Cúcuta",
            "date": future_day.strftime("%Y-%m-%d"),
        },
    ).content.decode()
    assert search_html.count(day_str) == 1
