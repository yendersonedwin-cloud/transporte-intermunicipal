"""Configuración local con PostgreSQL y correo visible en consola."""

from .base import *  # noqa: F403
from .base import env

SECRET_KEY = env.str("SECRET_KEY", default="local-development-signing-key-for-demo-only")
DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
DATABASES = {
    "default": env.db(
        "DATABASE_URL", default="postgresql://transport:transport@localhost:5432/transport"
    )
}
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
