"""Entorno aislado para pruebas rápidas y pruebas opcionales con PostgreSQL."""

from .base import *  # noqa: F403
from .base import env

SECRET_KEY = "isolated-test-environment-signing-key-only"
DATABASES = {"default": env.db("TEST_DATABASE_URL", default="sqlite://:memory:")}
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
