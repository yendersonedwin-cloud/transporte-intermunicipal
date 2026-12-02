"""Límite compartido por dirección de origen para formularios de acceso."""

from functools import wraps
from hashlib import sha256

from django.core.cache import cache
from django.http import JsonResponse
from django.utils.translation import gettext_lazy as _


def limit_attempts(group: str, maximum: int):
    """Limita los envíos durante diez minutos contados desde el primer intento."""

    def decorate(view):
        """Comparte la protección entre las distintas entradas del mismo flujo."""

        @wraps(view)
        def limited(request, *args, **kwargs):
            """Cuenta envíos POST sin guardar direcciones IP en texto plano."""
            if request.method == "POST":
                address = request.META.get("REMOTE_ADDR", "")
                key = f"accounts:{group}:{sha256(address.encode()).hexdigest()}"
                if not cache.add(key, 1, timeout=600):
                    try:
                        count = cache.incr(key)
                    except ValueError:
                        cache.add(key, 1, timeout=600)
                        count = 1
                    if count > maximum:
                        return JsonResponse(
                            {"detail": _("Demasiados intentos. Inténtalo más tarde.")}, status=429
                        )
            return view(request, *args, **kwargs)

        return limited

    return decorate
