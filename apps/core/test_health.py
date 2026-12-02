"""Verifica el punto de entrada compartido antes de incorporar los dominios."""

from django.test import SimpleTestCase
from django.urls import reverse


class HealthTests(SimpleTestCase):
    """Comprueba la respuesta del proceso sin depender de una base de datos."""

    def test_health(self) -> None:
        """Permite supervisar el servicio desde una petición pública."""
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
