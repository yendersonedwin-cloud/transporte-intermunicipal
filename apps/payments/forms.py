"""Validación de los datos públicos de pago y cancelación."""

from django import forms
from django.utils.translation import gettext_lazy as _

from .models import PaymentMethod


class PayForm(forms.Form):
    """Acepta únicamente el medio de pago simulado."""

    method = forms.ChoiceField(label=_("Medio de pago"), choices=PaymentMethod.choices)
    attempt_id = forms.UUIDField(required=False, widget=forms.HiddenInput)


class CancelForm(forms.Form):
    """Conserva el porcentaje mostrado para validar el consentimiento."""

    reason = forms.CharField(label=_("Motivo (opcional)"), max_length=200, required=False)
    percentage = forms.IntegerField(widget=forms.HiddenInput)
