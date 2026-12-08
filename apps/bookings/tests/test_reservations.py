"""Recorridos completos, límites y exclusión de compradores concurrentes."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from django.core.exceptions import ValidationError
from django.db import close_old_connections, connection, connections
from django.utils import timezone

from apps.accounts.models import User
from apps.routes.models import Bus, Driver, Route, Trip

from ..forms import PassengerForm
from ..models import Passenger, Purchase, SeatReservation
from ..services import SeatConflict, reserve

pytestmark = pytest.mark.django_db


@pytest.fixture
def trip():
    """Prepara una salida vigente con veinte sillas."""
    now = timezone.now()
    return Trip.objects.create(
        route=Route.objects.create(origin="Pamplona", destination="Cúcuta", duration_minutes=120),
        bus=Bus.objects.create(plate="ABC123", capacity=20),
        driver=Driver.objects.create(name="Carlos"),
        departure=now + timedelta(days=1),
        arrival=now + timedelta(days=1, hours=2),
        price=35000,
    )


@pytest.fixture
def owner():
    """Identifica a la persona que realiza la compra."""
    return User.objects.create_user("ana@example.com")


def passenger(n):
    """Asocia una identidad ficticia al número de silla."""
    return dict(number=n, name=f"Pasajero {n}", document_type="CITIZEN_ID", document=str(100 + n))


@pytest.mark.parametrize("numbers", [[1], [1, 2, 3, 4, 5]])
def test_group(owner, trip, numbers):
    """Cobra la tarifa del viaje por cada pasajero registrado."""
    purchase = reserve(owner, trip.pk, [passenger(n) for n in numbers])
    assert purchase.seats.count() == len(numbers)
    assert purchase.total == len(numbers) * 35000


@pytest.mark.parametrize("numbers", [[], [1, 2, 3, 4, 5, 6], [1, 1], [21]])
def test_invalid_group(owner, trip, numbers):
    """Descarta tamaños, duplicados y numeración fuera del bus."""
    with pytest.raises(ValidationError):
        reserve(owner, trip.pk, [passenger(n) for n in numbers])
    assert not Purchase.objects.exists()


def test_flow(client, owner, trip):
    """Recorre selección, identificación del pasajero y resumen personal."""
    url = f"/bookings/trips/{trip.pk}/seats/"
    assert client.get(url).status_code == 302
    client.force_login(owner)
    assert 'name="seat"' in client.get(url).content.decode()
    response = client.post(url, {"seat": ["5"]})

    assert response.status_code == 200
    assert "bookings/passengers.html" in [template.name for template in response.templates]
    assert 'name="seat-5-name"' in response.content.decode()
    response = client.post(
        url,
        {
            "step": "reserve",
            "seat": ["5"],
            "seat-5-name": "Ana",
            "seat-5-document_type": "CITIZEN_ID",
            "seat-5-document": "101",
        },
        follow=True,
    )
    assert "Tiempo restante" in response.content.decode()
    assert Purchase.objects.count() == 1
    other = User.objects.create_user("otra@example.com")
    client.force_login(other)
    assert client.get(response.redirect_chain[-1][0]).status_code == 404
    denied = client.post(
        "/api/v1/purchases/",
        {"trip": trip.pk, "passengers": [passenger(5), passenger(6)]},
        content_type="application/json",
    )
    assert denied.status_code == 409
    assert not SeatReservation.objects.filter(number=6).exists()


def test_expiry(client, owner, trip):
    """Al cumplirse diez minutos la silla puede reservarse otra vez."""
    from unittest.mock import patch

    now = timezone.now()
    with patch("apps.bookings.services.timezone.now", return_value=now):
        purchase = reserve(owner, trip.pk, [passenger(5)])
    assert purchase.expires_at == now + timedelta(minutes=10)
    client.force_login(owner)
    with patch("apps.bookings.services.timezone.now", return_value=purchase.expires_at):
        assert client.get(f"/api/v1/purchases/{purchase.pk}/").json()["status"] == "EXPIRED"
        reserve(owner, trip.pk, [passenger(5)])
    assert SeatReservation.objects.filter(number=5, status="HELD").count() == 1


@pytest.mark.django_db(transaction=True)
def test_concurrent_buyers(trip, owner):
    """Dos conexiones PostgreSQL compiten por la última silla elegida."""
    if connection.vendor != "postgresql":
        pytest.skip("La prueba requiere bloqueos de fila de PostgreSQL")
    other = User.objects.create_user("otro@example.com")
    gate = Barrier(2)

    def attempt(buyer):
        """Abre una conexión independiente y espera al segundo comprador."""
        close_old_connections()
        try:
            gate.wait(timeout=10)
            reserve(buyer, trip.pk, [passenger(5)])
            return "ok"
        except SeatConflict:
            return "conflict"
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(attempt, [owner, other])) == ["conflict", "ok"]
    assert Purchase.objects.count() == 1


def test_pending_list_and_cancel_web_and_api(client, owner, trip):
    """Lista reservas pendientes vigentes con tiempo restante y permite cancelar."""
    purchase = reserve(owner, trip.pk, [passenger(5)])
    other = User.objects.create_user("otro2@example.com")
    client.force_login(owner)

    page = client.get("/bookings/pending/")
    assert page.status_code == 200
    html = page.content.decode()
    assert f"RESERVA #{purchase.pk}" in html
    assert "Continuar al pago" in html
    assert "Cancelar reserva" in html

    api_list = client.get("/api/v1/purchases/pending/")
    assert api_list.status_code == 200
    assert len(api_list.json()) == 1
    assert api_list.json()[0]["id"] == purchase.pk

    # Otro cliente no puede cancelar ni consultar la reserva ajena.
    client.force_login(other)
    assert client.post(f"/bookings/purchases/{purchase.pk}/cancel/").status_code == 404
    assert client.post(f"/api/v1/purchases/{purchase.pk}/cancel/").status_code == 404

    client.force_login(owner)
    cancelled = client.post(f"/bookings/purchases/{purchase.pk}/cancel/", follow=True)
    assert cancelled.status_code == 200
    purchase.refresh_from_db()
    assert purchase.status == "CANCELLED"
    assert client.get("/api/v1/purchases/pending/").json() == []

    # Una vez cancelada, otro cliente puede tomar la misma silla.
    new_purchase = reserve(other, trip.pk, [passenger(5)])
    assert new_purchase.seats.get().number == 5


def test_passenger_document_requires_digits(client, owner, trip):
    """Rechaza documentos no numéricos tanto en el formulario web como en la API."""
    client.force_login(owner)
    form_page = client.post(f"/bookings/trips/{trip.pk}/seats/", {"seat": ["5"]}).content.decode()
    assert 'pattern="[0-9]+"' in form_page
    assert 'inputmode="numeric"' in form_page

    invalid_web = client.post(
        f"/bookings/trips/{trip.pk}/seats/",
        {
            "step": "reserve",
            "seat": ["5"],
            "seat-5-name": "Ana",
            "seat-5-document_type": "CITIZEN_ID",
            "seat-5-document": "No tiene",
        },
    )
    assert invalid_web.status_code == 200
    assert not Purchase.objects.exists()

    invalid_api = client.post(
        "/api/v1/purchases/",
        {
            "trip": trip.pk,
            "passengers": [
                {
                    "number": 5,
                    "name": "Ana",
                    "document_type": "CITIZEN_ID",
                    "document": "No tiene",
                }
            ],
        },
        content_type="application/json",
    )
    assert invalid_api.status_code == 400
    assert not Purchase.objects.exists()


def test_passenger_passport_and_text_document_preservation(client, owner, trip):
    """Acepta el pasaporte alfanumérico y conserva documentos numéricos como texto."""
    client.force_login(owner)

    web_form = PassengerForm(
        {
            "seat-4-name": "Ana Pasajera",
            "seat-4-document_type": "PASSPORT",
            "seat-4-document": "AB123456",
        },
        prefix="seat-4",
    )
    assert web_form.is_valid()
    assert "pattern" not in web_form.fields["document"].widget.attrs
    web_response = client.post(
        f"/bookings/trips/{trip.pk}/seats/",
        {
            "step": "reserve",
            "seat": ["4"],
            "seat-4-name": "Ana Pasajera",
            "seat-4-document_type": "PASSPORT",
            "seat-4-document": "AB123456",
        },
    )
    assert web_response.status_code == 302
    assert Passenger.objects.get(document_type="PASSPORT").document == "AB123456"

    def api_purchase(number, document_type, document):
        return client.post(
            "/api/v1/purchases/",
            {
                "trip": trip.pk,
                "passengers": [
                    {
                        "number": number,
                        "name": "Ana Pasajera",
                        "document_type": document_type,
                        "document": document,
                    }
                ],
            },
            content_type="application/json",
        )

    passport_response = api_purchase(5, "PASSPORT", "CD654321")
    assert passport_response.status_code == 201
    assert Passenger.objects.get(document="CD654321").document == "CD654321"

    zero_padded_response = api_purchase(6, "CITIZEN_ID", "00123456")
    assert zero_padded_response.status_code == 201
    assert Passenger.objects.get(document="00123456").document == "00123456"

    rejected = api_purchase(7, "CITIZEN_ID", "AB123456")
    assert rejected.status_code == 400
    assert Purchase.objects.count() == 3

    # La validación de dominio protege el servicio aunque se omita el formulario/API.
    with pytest.raises(ValidationError):
        reserve(
            owner,
            trip.pk,
            [
                {
                    "number": 7,
                    "name": "Cliente directo",
                    "document_type": "CITIZEN_ID",
                    "document": "AB123456",
                }
            ],
        )
