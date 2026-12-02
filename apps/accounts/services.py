"""Registro público de compradores."""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils.translation import gettext_lazy as _

from .models import User


def register_customer(
    *, email: str, password: str, name: str, document_type: str, document: str, phone: str
) -> User:
    """Registra un cliente sin privilegios administrativos.

    Args:
        email: Correo del titular.
        password: Contraseña elegida por el titular.
        name: Nombre completo.
        document_type: Tipo de identificación.
        document: Número del documento.
        phone: Teléfono de contacto.

    Returns:
        Cuenta persistida con su contraseña protegida por hash.

    Raises:
        ValidationError: Los datos son inválidos o el correo ya está registrado.
    """
    user = User(
        email=email.strip().lower(),
        name=name,
        document_type=document_type,
        document=document,
        phone=phone,
    )
    validate_password(password, user)
    user.set_password(password)
    user.full_clean()
    try:
        with transaction.atomic():
            user.save(force_insert=True)
    except IntegrityError:
        if User.objects.filter(email__iexact=user.email).exists():
            raise ValidationError(_("Este correo ya está registrado.")) from None
        raise
    return user
