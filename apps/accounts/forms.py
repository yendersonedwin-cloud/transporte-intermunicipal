"""Campos que el cliente puede enviar durante el registro."""

from django import forms
from django.contrib.auth.password_validation import (
    password_validators_help_text_html,
)
from django.utils.translation import gettext_lazy as _

from apps.core.validators import PASSPORT_DOCUMENT_TYPE, validate_document_for_type

from .models import User


class RegistrationForm(forms.ModelForm):
    """Recoge la identidad del titular y pide confirmar su contraseña."""

    password = forms.CharField(
        label=_("Contraseña"),
        strip=False,
        widget=forms.PasswordInput,
        help_text=password_validators_help_text_html(),
    )
    confirmation = forms.CharField(
        label=_("Confirmar contraseña"),
        strip=False,
        widget=forms.PasswordInput,
        help_text=_("Escribe nuevamente tu contraseña para confirmarla."),
    )

    class Meta:
        """Expone únicamente los datos editables por el cliente."""

        model = User
        fields = ["name", "email", "document_type", "document", "phone"]
        widgets = {"document": forms.TextInput()}

    def __init__(self, *args, **kwargs):
        """Ajusta la sugerencia del navegador al tipo actualmente seleccionado."""
        super().__init__(*args, **kwargs)
        document_type = self.data.get("document_type") or self.initial.get("document_type")
        attrs = self.fields["document"].widget.attrs
        if document_type != PASSPORT_DOCUMENT_TYPE:
            attrs.update(
                {
                    "inputmode": "numeric",
                    "pattern": "[0-9]+",
                    "title": _("Ingresa únicamente caracteres numéricos."),
                }
            )

    def clean_document(self):
        """Rechaza formatos incompatibles antes de enviar el registro al servicio."""
        value = self.cleaned_data["document"]
        document_type = self.cleaned_data.get("document_type")
        if document_type:
            try:
                validate_document_for_type(document_type, value)
            except forms.ValidationError as error:
                raise forms.ValidationError(error.messages) from None
        return value

    def clean_confirmation(self) -> str:
        """Evita crear una cuenta con una contraseña escrita por error."""
        value = self.cleaned_data["confirmation"]
        if self.cleaned_data.get("password") != value:
            raise forms.ValidationError(_("Las contraseñas deben coincidir."))
        return value


class RegistrationEmailForm(forms.Form):
    """Solicita el correo al que se enviará el enlace de registro."""

    email = forms.EmailField(label=_("Correo electrónico"))
