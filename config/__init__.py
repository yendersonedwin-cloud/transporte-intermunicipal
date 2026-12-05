"""Paquete del sistema de transporte intermunicipal."""

from .celery import app as celery_app

__all__ = ("celery_app",)
