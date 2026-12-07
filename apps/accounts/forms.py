"""Campos que el cliente puede enviar durante el registro."""

from django import forms
from django.contrib.auth.password_validation import (
    password_validators_help_text_html,
)
from django.utils.translation import gettext_lazy as _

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
        widgets = {
            "document": forms.TextInput(
                attrs={
                    "inputmode": "numeric",
                    "pattern": "[0-9]+",
                    "title": _("Ingresa únicamente caracteres numéricos."),
                }
            )
        }

    def clean_confirmation(self) -> str:
        """Evita crear una cuenta con una contraseña escrita por error."""
        value = self.cleaned_data["confirmation"]
        if self.cleaned_data.get("password") != value:
            raise forms.ValidationError(_("Las contraseñas deben coincidir."))
        return value
