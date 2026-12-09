"""Consulta de sillas y compras del titular mediante la API."""

from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.urls import path
from django.utils import timezone
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response

from apps.accounts.models import DocumentType
from apps.core.validators import validate_document_for_type
from apps.routes.models import Trip
from apps.routes.selectors import upcoming_trips

from ..selectors import own_purchase, pending_purchases, seat_map
from ..services import SeatConflict, cancel_reservation, refresh_trip, reserve


class PassengerInput(serializers.Serializer):
    """Valida la identidad y número de silla recibidos."""

    number = serializers.IntegerField(min_value=1)
    name = serializers.CharField(max_length=150)
    document_type = serializers.ChoiceField(choices=DocumentType.choices)
    document = serializers.CharField(max_length=32)

    def validate(self, attrs):
        """Aplica al documento la regla del tipo declarado en el mismo objeto."""
        try:
            validate_document_for_type(attrs["document_type"], attrs["document"])
        except ValidationError as error:
            raise serializers.ValidationError({"document": error.messages}) from None
        return attrs


class PurchaseInput(serializers.Serializer):
    """Limita el número de pasajeros de una única salida."""

    trip = serializers.PrimaryKeyRelatedField(queryset=Trip.objects.all())
    passengers = PassengerInput(many=True, min_length=1, max_length=5)


@api_view(["GET"])
def seats(request, trip_id):
    """Muestra la disponibilidad de una salida futura."""
    get_object_or_404(upcoming_trips(), pk=trip_id)
    return Response(seat_map(refresh_trip(trip_id)))


@api_view(["POST"])
def purchases(request):
    """Crea una compra temporal para el usuario autenticado."""
    form = PurchaseInput(data=request.data)
    form.is_valid(raise_exception=True)
    try:
        purchase = reserve(
            request.user, form.validated_data["trip"].pk, form.validated_data["passengers"]
        )
    except ValidationError as error:
        return Response(
            {"detail": " ".join(error.messages)},
            status=409 if isinstance(error, SeatConflict) else 400,
        )
    return Response(
        {
            "id": purchase.pk,
            "total": purchase.total,
            "status": purchase.status,
            "expires_at": purchase.expires_at,
        },
        status=201,
    )


@api_view(["GET"])
def pending(request):
    """Lista las reservas pendientes vigentes del titular con su vencimiento original."""
    now = timezone.now()
    return Response(
        [
            {
                "id": purchase.pk,
                "trip": purchase.trip_id,
                "total": purchase.total,
                "status": purchase.status,
                "expires_at": purchase.expires_at,
                "remaining_seconds": max(0, int((purchase.expires_at - now).total_seconds())),
                "seats": [seat.number for seat in purchase.seats.all()],
            }
            for purchase in pending_purchases(request.user)
        ]
    )


@api_view(["GET"])
def detail(request, pk):
    """Permite al titular consultar el estado y las sillas de su compra."""
    purchase = own_purchase(request.user, pk)
    remaining = max(0, int((purchase.expires_at - timezone.now()).total_seconds()))
    return Response(
        {
            "id": pk,
            "total": purchase.total,
            "status": purchase.status,
            "expires_at": purchase.expires_at,
            "remaining_seconds": remaining,
            "seats": [seat.number for seat in purchase.seats.all()],
        }
    )


@api_view(["POST"])
def cancel_api(request, pk):
    """Cancela una reserva pendiente del titular y libera sus sillas."""
    try:
        purchase = cancel_reservation(request.user, pk)
    except ValidationError as error:
        return Response({"detail": " ".join(error.messages)}, status=409)
    return Response({"id": purchase.pk, "status": purchase.status})


urlpatterns = [
    path("trips/<int:trip_id>/seats/", seats),
    path("purchases/", purchases),
    path("purchases/pending/", pending),
    path("purchases/<int:pk>/", detail),
    path("purchases/<int:pk>/cancel/", cancel_api),
]
