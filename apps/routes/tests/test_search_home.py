"""Comprueba la búsqueda pública y la navegación de inicio."""

import pytest
from django.utils import timezone

from apps.routes.tests.test_dispatch import setup_trip  # noqa: F401, F811

pytestmark = pytest.mark.django_db


def test_accent_insensitive_search(client, setup_trip):  # noqa: F811
    """Acepta ciudades sin tildes en web y API."""
    _, _, trip = setup_trip
    params = {
        "origin": "pamplona",
        "destination": "cucuta",
        "date": timezone.localdate(trip.departure),
    }
    assert client.get("/", params).context["trips"].count() == 1
    assert client.get("/api/v1/trips/", params).json()["count"] == 1


def test_home_empty_state(client):
    """Ofrece una acción cuando no existen viajes futuros."""
    response = client.get("/")
    assert response.status_code == 200
    assert "Buscar otros viajes" in response.content.decode()


def test_home_shows_route_duration_in_hours(client, setup_trip):  # noqa: F811
    """La tarjeta de destinos expresa la duración en horas desde el servidor."""
    html = client.get("/").content.decode()
    assert 'data-minutes="120">2 h</span>' in html
    assert "120 min" not in html
