"""Comprobación pública del proceso sin consultar datos de pasajeros."""

from django.http import HttpRequest, JsonResponse
from django.views.decorators.http import require_safe


@require_safe
def health(request: HttpRequest) -> JsonResponse:
    """Permite comprobar que el proceso web responde.

    Args:
        request: Solicitud de comprobación del servidor.

    Returns:
        Indicador estable para los monitores de disponibilidad.
    """
    return JsonResponse({"status": "ok"})
