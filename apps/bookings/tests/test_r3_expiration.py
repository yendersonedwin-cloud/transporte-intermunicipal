"""R3 — Comprobar el vencimiento automático sin visitar el mapa."""

import logging
from datetime import timedelta

import pytest
from django.conf import settings
from django.utils import timezone

from apps.bookings.models import PurchaseStatus, SeatStatus
from apps.bookings.services import reserve
from apps.bookings.tasks import expire_pending_reservations
from apps.payments.services import pay

from .r_scenario import passenger

pytestmark = [pytest.mark.django_db, pytest.mark.r3]


def test_r3_worker_interval_and_ttl():
    """Documenta el intervalo de Beat y el plazo de reserva pedidos a W y B."""
    assert settings.RESERVATION_EXPIRATION_INTERVAL_SECONDS == 30
    assert settings.RESERVATION_TTL_MINUTES == 10
    schedule = settings.CELERY_BEAT_SCHEDULE["expire-pending-reservations"]
    assert schedule["task"] == "apps.bookings.tasks.expire_pending_reservations"
    assert schedule["schedule"] == 30


def test_r3_expires_without_opening_seat_map(r1, caplog):
    """Crea una reserva, la deja vencer y verifica EXPIRED y RELEASED tras un ciclo."""
    before = timezone.now()
    purchase = reserve(r1["client_a"], r1["trip"].pk, [passenger(7)])
    purchase.expires_at = before - timedelta(seconds=5)
    purchase.save(update_fields=["expires_at"])
    with caplog.at_level(logging.INFO, logger="apps.bookings.tasks"):
        expire_pending_reservations()
        expire_pending_reservations()
    after = timezone.now()
    purchase.refresh_from_db()
    assert purchase.status == PurchaseStatus.EXPIRED
    assert purchase.seats.get().status == SeatStatus.RELEASED
    assert purchase.expires_at < after
    assert "reservation.expiration.completed" in caplog.text


def test_r3_paid_purchase_stays_confirmed_after_cycle(r1):
    """Una compra ya pagada sigue confirmada aunque el plazo haya pasado."""
    pending = reserve(r1["client_a"], r1["trip"].pk, [passenger(8)])
    paid = reserve(r1["client_b"], r1["trip"].pk, [passenger(9)])
    pay(r1["client_b"], paid.pk, "PSE")
    now = timezone.now()
    pending.expires_at = now - timedelta(minutes=1)
    pending.save(update_fields=["expires_at"])
    paid.expires_at = now - timedelta(minutes=1)
    paid.save(update_fields=["expires_at"])
    expire_pending_reservations()
    expire_pending_reservations()
    pending.refresh_from_db()
    paid.refresh_from_db()
    assert pending.status == PurchaseStatus.EXPIRED
    assert pending.seats.get().status == SeatStatus.RELEASED
    assert paid.status == PurchaseStatus.CONFIRMED
    assert paid.seats.get().status == SeatStatus.SOLD
