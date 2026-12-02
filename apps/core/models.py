"""Campos de auditoría compartidos por los registros del negocio."""

from django.db import models
from django.utils.translation import gettext_lazy as _


class BaseModel(models.Model):
    """Registra cuándo se crea y cuándo se modifica cada entidad."""

    created_at = models.DateTimeField(_("fecha de creación"), auto_now_add=True)
    updated_at = models.DateTimeField(_("última modificación"), auto_now=True)

    class Meta:
        """Comparte los campos sin crear una tabla adicional."""

        abstract = True
