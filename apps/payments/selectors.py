"""Consulta de tiquetes y sus comprobantes según titularidad."""

from .models import Ticket


def own_tickets(owner):
    """Recupera los tiquetes del titular con los datos necesarios para presentarlos."""
    return (
        Ticket.objects.filter(reservation__purchase__owner=owner)
        .select_related(
            "reservation__passenger",
            "reservation__trip__route",
            "reservation__purchase",
            "cancellation__refund",
        )
        .order_by("-issued_at", "pk")
    )
