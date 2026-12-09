"""Identidad del comprador y permisos administrativos."""

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower
from django.utils.translation import gettext_lazy as _

from apps.core.validators import validate_document_for_type


class DocumentType(models.TextChoices):
    """Documentos admitidos para identificar al titular."""

    CITIZEN_ID = "CITIZEN_ID", _("Cédula de ciudadanía")
    FOREIGN_ID = "FOREIGN_ID", _("Cédula de extranjería")
    PASSPORT = "PASSPORT", _("Pasaporte")
    ID_CARD = "ID_CARD", _("Tarjeta de identidad")


class UserManager(BaseUserManager):
    """Normaliza el correo utilizado como identificador de acceso."""

    def get_by_natural_key(self, username: str):
        """Permite ingresar sin distinguir mayúsculas en el correo."""
        return self.get(email__iexact=username.strip())

    def create_user(self, email: str, password: str | None = None, **fields):
        """Guarda una identidad con correo normalizado y contraseña cifrada por hash."""
        if not email:
            raise ValueError(_("Escribe un correo."))
        user = self.model(email=email.strip().lower(), **fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, password: str, **fields):
        """Crea una cuenta administrativa con privilegios explícitos."""
        for key in ("is_staff", "is_superuser"):
            if not fields.setdefault(key, True):
                raise ValueError(_("El administrador necesita permisos completos."))
        return self.create_user(email, password, **fields)


class User(AbstractUser):
    """Usa correo para iniciar sesión e is_staff para el rol administrativo."""

    username = None
    first_name = None
    last_name = None
    email = models.EmailField(_("correo"), unique=True)
    name = models.CharField(_("nombre completo"), max_length=150)
    document_type = models.CharField(_("tipo de documento"), max_length=16, choices=DocumentType)
    document = models.CharField(_("número de documento"), max_length=32)
    phone = models.CharField(_("teléfono"), max_length=32)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "document_type", "document", "phone"]
    objects = UserManager()

    class Meta:
        """Impide duplicados incluso si dos registros llegan al mismo tiempo."""

        constraints = [models.UniqueConstraint(Lower("email"), name="accounts_email_lower_unique")]

    def clean(self) -> None:
        """Valida la identidad conservando el documento como texto."""
        super().clean()
        if self.document and self.document_type:
            try:
                validate_document_for_type(self.document_type, self.document)
            except ValidationError as error:
                raise ValidationError({"document": error.messages}) from None

    def get_full_name(self) -> str:
        """Devuelve el nombre registrado para la cuenta."""
        return self.name

    def get_short_name(self) -> str:
        """Devuelve el primer nombre para el saludo."""
        return self.name.split()[0] if self.name else self.email


class RegistrationInvitation(models.Model):
    """Autoriza completar el registro desde un enlace enviado al titular."""

    email = models.EmailField()
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField(db_index=True)
    profile = models.JSONField(default=dict)
