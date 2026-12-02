"""Contrato sustituible de la pasarela y simulador sin credenciales."""

from decimal import Decimal
from typing import Protocol

from django.conf import settings


class PaymentGateway(Protocol):
    """Cada referencia representa una única operación en el proveedor."""

    def authorize(self, reference: str, amount: Decimal, method: str) -> bool:
        """Autoriza una transacción identificada por referencia."""
        ...

    def refund(self, reference: str, payment_reference: str, amount: Decimal) -> bool:
        """Devuelve parte de un pago utilizando una referencia propia."""
        ...


class FakePaymentGateway:
    """Simula validación por tarjeta o PSE sin mover dinero."""

    def authorize(self, reference: str, amount: Decimal, method: str) -> bool:
        """Permite provocar rechazos por método para practicar los flujos."""
        return method not in settings.FAKE_REJECT_METHODS

    def refund(self, reference: str, payment_reference: str, amount: Decimal) -> bool:
        """Aprueba la devolución simulada del importe solicitado."""
        return True
