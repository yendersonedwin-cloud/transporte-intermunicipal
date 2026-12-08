"""Comprueba que el documento acepte únicamente dígitos ASCII."""

import pytest
from django.core.exceptions import ValidationError

from apps.core.validators import numeric_document_validator


@pytest.mark.parametrize("value", ["1", "0123456789", "1098765432"])
def test_numeric_document_accepts_ascii_digits(value):
    """Admite documentos formados solo por los dígitos 0 a 9."""
    numeric_document_validator(value)


@pytest.mark.parametrize(
    "value", ["", "No tiene", "12 3", "12-3", "123\n", "٣٤٥", "１２３", "R1-001"]
)
def test_numeric_document_rejects_everything_else(value):
    """Rechaza texto, espacios, saltos de línea finales y dígitos no ASCII."""
    with pytest.raises(ValidationError):
        numeric_document_validator(value)
