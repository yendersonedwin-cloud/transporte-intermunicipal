"""Consultas REST de rutas y viajes sin datos personales del conductor."""

from django.urls import path
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, serializers
from rest_framework.permissions import AllowAny

from ..models import Route, Trip
from ..selectors import TripFilter, upcoming_trips


class RouteSerializer(serializers.ModelSerializer):
    """Representa los datos públicos de un trayecto."""

    class Meta:
        """Campos visibles para el pasajero."""

        model = Route
        fields = ("id", "origin", "destination", "duration_minutes")


class TripSerializer(serializers.ModelSerializer):
    """Incluye el recorrido y la capacidad total del vehículo."""

    route = RouteSerializer()
    capacity = serializers.IntegerField(source="bus.capacity")

    class Meta:
        """Datos publicados sobre la salida."""

        model = Trip
        fields = ("id", "route", "departure", "arrival", "price", "capacity")


class RouteList(generics.ListAPIView):
    """Entrega el catálogo público de rutas activas."""

    permission_classes = [AllowAny]
    serializer_class = RouteSerializer
    queryset = Route.objects.filter(active=True).order_by("origin", "destination", "pk")


class TripList(generics.ListAPIView):
    """Lista las salidas disponibles para consulta."""

    permission_classes = [AllowAny]
    serializer_class = TripSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_class = TripFilter

    def get_queryset(self):
        """Evalúa la hora de salida en cada petición."""
        return upcoming_trips()


urlpatterns = [path("routes/", RouteList.as_view()), path("trips/", TripList.as_view())]
