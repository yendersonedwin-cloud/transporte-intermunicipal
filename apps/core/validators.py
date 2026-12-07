"""Validadores compartidos de identidad y formato."""

from django.core.validators import RegexValidator
from django.utils.translation import gettext_lazy as _

numeric_document_validator = RegexValidator(
    regex=r"\A[0-9]+\Z",
    message=_("El número de documento debe contener únicamente caracteres numéricos."),
)
