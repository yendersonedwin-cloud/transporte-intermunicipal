"""Tareas periódicas para las reservas de transporte."""

import logging

from celery import shared_task
from django.utils import timezone

from .models import Purchase, PurchaseStatus
from .services import refresh_trip

logger = logging.getLogger(__name__)


@shared_task
def expire_pending_reservations() -> None:
    """Revisa los viajes que tienen compras pendientes vencidas."""
    now = timezone.now()

    trip_ids = list(
        Purchase.objects.filter(
            status=PurchaseStatus.PENDING,
            expires_at__lte=now,
        )
        .order_by("trip_id")
        .values_list("trip_id", flat=True)
        .distinct()
    )

    for trip_id in trip_ids:
        refresh_trip(trip_id)

    logger.info(
        "reservation.expiration.completed",
        extra={
            "event": "reservation.expiration.completed",
            "reviewed_trips": len(trip_ids),
        },
    )
