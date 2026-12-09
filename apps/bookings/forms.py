"""Selección de sillas e identidad por pasajero."""

from django import forms
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import DocumentType
from apps.core.validators import PASSPORT_DOCUMENT_TYPE, validate_document_for_type


class PassengerForm(forms.Form):
    """Valida los datos de un pasajero para una silla concreta."""

    name = forms.CharField(label=_("Nombre completo"), max_length=150)
    document_type = forms.ChoiceField(label=_("Tipo de documento"), choices=DocumentType.choices)
    document = forms.CharField(
        label=_("Número de documento"),
        max_length=32,
        widget=forms.TextInput(),
    )

    def __init__(self, *args, **kwargs):
        """Muestra restricción numérica solo para los tipos que la requieren."""
        super().__init__(*args, **kwargs)
        document_type = self.data.get(self.add_prefix("document_type")) or self.initial.get(
            "document_type"
        )
        if document_type != PASSPORT_DOCUMENT_TYPE:
            self.fields["document"].widget.attrs.update(
                {
                    "inputmode": "numeric",
                    "pattern": "[0-9]+",
                    "title": _("Ingresa únicamente caracteres numéricos."),
                }
            )

    def clean_document(self):
        """Valida el documento de acuerdo con el tipo enviado para el pasajero."""
        value = self.cleaned_data["document"]
        document_type = self.cleaned_data.get("document_type")
        if document_type:
            try:
                validate_document_for_type(document_type, value)
            except forms.ValidationError as error:
                raise forms.ValidationError(error.messages) from None
        return value
