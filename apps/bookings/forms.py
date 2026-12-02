"""Selección de sillas e identidad por pasajero."""

from django import forms
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import DocumentType


class PassengerForm(forms.Form):
    """Valida los datos de un pasajero para una silla concreta."""

    name = forms.CharField(label=_("Nombre completo"), max_length=150)
    document_type = forms.ChoiceField(label=_("Tipo de documento"), choices=DocumentType.choices)
    document = forms.CharField(label=_("Número de documento"), max_length=32)
