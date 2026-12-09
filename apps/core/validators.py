"""Validadores compartidos de identidad y formato."""

import re

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.utils.translation import gettext_lazy as _

NUMERIC_DOCUMENT_TYPES = frozenset({"CITIZEN_ID", "FOREIGN_ID", "ID_CARD"})
PASSPORT_DOCUMENT_TYPE = "PASSPORT"

numeric_document_validator = RegexValidator(
    regex=r"\A[0-9]+\Z",
    message=_("El número de documento debe contener únicamente caracteres numéricos."),
)


def validate_document_for_type(document_type: str, value: str) -> None:
    """Valida un documento de texto según el tipo de identificación elegido.

    Los números de cédula y la tarjeta de identidad admiten solo dígitos ASCII;
    el pasaporte admite letras y dígitos ASCII, por ejemplo ``AB123456``.
    """
    if document_type in NUMERIC_DOCUMENT_TYPES:
        numeric_document_validator(value)
    elif document_type == PASSPORT_DOCUMENT_TYPE and not re.fullmatch(r"[A-Za-z0-9]+", value or ""):
        raise ValidationError(
            _("El pasaporte debe contener únicamente letras y números, sin espacios.")
        )
