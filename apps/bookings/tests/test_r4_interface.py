"""R4 — Validar la interfaz de búsqueda y selección en celular y computador."""

from pathlib import Path

import pytest
from django.conf import settings
from django.test import Client
from django.utils import timezone

from apps.bookings.services import reserve

from .r_scenario import TRIP_PRICE, passenger

pytestmark = [pytest.mark.django_db, pytest.mark.r4]

DESKTOP_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
MOBILE_UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)


def _client(user_agent):
    """Construye un cliente HTTP con el agente de usuario del dispositivo."""
    return Client(HTTP_USER_AGENT=user_agent)


def _search(client, trip):
    """Ejecuta la búsqueda pública Pamplona–Cúcuta en la fecha del viaje."""
    return client.get(
        "/",
        {
            "origin": "Pamplona",
            "destination": "Cúcuta",
            "date": timezone.localdate(trip.departure),
        },
    )


@pytest.mark.parametrize("user_agent,device", [(DESKTOP_UA, "computador"), (MOBILE_UA, "celular")])
def test_r4_search_and_seat_selection(r1, user_agent, device):
    """Recorre búsqueda y apertura del mapa desde celular y computador."""
    del device
    client = _client(user_agent)
    trip = r1["trip"]
    failed_step = None
    try:
        failed_step = "buscar_viaje"
        search = _search(client, trip)
        assert search.status_code == 200
        body = search.content.decode()
        assert "Elegir sillas" in body
        assert str(trip.pk) in body
        assert "width=device-width" in body

        failed_step = "abrir_mapa"
        client.force_login(r1["client_a"])
        seats = client.get(f"/bookings/trips/{trip.pk}/seats/")
        assert seats.status_code == 200
        html = seats.content.decode()
        assert 'name="seat"' in html
        assert "20 sillas" in html

        failed_step = "contador_y_total"
        assert 'id="seat-count"' in html
        assert 'id="amount"' in html
        assert f'data-price="{TRIP_PRICE}' in html.replace(".00", "")
        passengers = client.post(f"/bookings/trips/{trip.pk}/seats/", {"seat": ["3", "4"]})
        assert passengers.status_code == 200
        passenger_html = passengers.content.decode()
        assert "Pasajero 1" in passenger_html
        assert "Silla 3" in passenger_html
        assert "70000" in passenger_html.replace(".", "").replace(",", "")
    except AssertionError:
        raise AssertionError(f"Primer paso que falla: {failed_step}") from None


def test_r4_counter_script_and_responsive_assets():
    """Comprueba el contador, el total y los ajustes de celular en el código estático."""
    base = Path(settings.BASE_DIR)
    seats_js = (base / "apps/bookings/static/bookings/seats.js").read_text(encoding="utf-8")
    assert "seatCount.textContent" in seats_js
    assert "price * count" in seats_js
    home_css = (base / "apps/routes/static/routes/home.css").read_text(encoding="utf-8")
    picker_css = (base / "apps/bookings/static/bookings/seat-picker.css").read_text(
        encoding="utf-8"
    )
    assert "@media (max-width: 560px)" in home_css
    assert "@media (max-width: 800px)" in picker_css
    assert ".booking-columns" in picker_css


def test_r4_message_when_another_buyer_takes_the_seat(r1):
    """Muestra el aviso cuando otro comprador ya ocupa la silla."""
    trip = r1["trip"]
    reserve(r1["client_a"], trip.pk, [passenger(5)])
    client = Client()
    client.force_login(r1["client_b"])
    page = client.get(f"/bookings/trips/{trip.pk}/seats/")
    html = page.content.decode()
    assert "Silla 5: reservada" in html
    conflict = client.post(f"/bookings/trips/{trip.pk}/seats/", {"seat": ["5"]})
    assert conflict.status_code == 200
    message = conflict.content.decode()
    assert "ya no está libre" in message or "Sillas sin disponibilidad" in message


def test_r4_live_browser_walkthrough_omitted_without_w2():
    """W2 (recorrido visual en navegador real) no forma parte de esta batería pytest."""
    pytest.skip(
        "Omitido: el recorrido visual celular/computador con W2 requiere la interfaz "
        "en ejecución y un navegador. Los casos HTTP y de assets sí se ejecutaron."
    )
