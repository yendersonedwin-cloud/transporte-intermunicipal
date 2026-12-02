"""Consulta de sillas y compras del titular mediante la API."""

from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.urls import path
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response

from apps.accounts.models import DocumentType
from apps.routes.models import Trip
from apps.routes.selectors import upcoming_trips

from ..selectors import own_purchase, seat_map
from ..services import SeatConflict, refresh_trip, reserve


class PassengerInput(serializers.Serializer):
    """Valida la identidad y número de silla recibidos."""

    number = serializers.IntegerField(min_value=1)
    name = serializers.CharField(max_length=150)
    document_type = serializers.ChoiceField(choices=DocumentType.choices)
    document = serializers.CharField(max_length=32)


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
def detail(request, pk):
    """Permite al titular consultar el estado y las sillas de su compra."""
    purchase = own_purchase(request.user, pk)
    return Response(
        {
            "id": pk,
            "total": purchase.total,
            "status": purchase.status,
            "expires_at": purchase.expires_at,
            "seats": [seat.number for seat in purchase.seats.all()],
        }
    )


urlpatterns = [
    path("trips/<int:trip_id>/seats/", seats),
    path("purchases/", purchases),
    path("purchases/<int:pk>/", detail),
]
