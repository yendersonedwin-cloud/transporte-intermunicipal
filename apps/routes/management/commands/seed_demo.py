"""Carga los datos de demostración de Vía Andina."""

import os
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.routes.models import Bus, Driver, Route, Trip
from apps.routes.services import save_trip

DEMO_DRIVER_DOCUMENT = "1000000003"


class Command(BaseCommand):
    """Prepara la ruta que utiliza el equipo en la demostración."""

    help = "Prepara datos de ejemplo para probar Vía Andina."

    def handle(self, *args, **options):
        """Crea la ruta de demostración o reutiliza una existente."""
        route = (
            Route.objects.filter(
                origin="Pamplona",
                destination="Cúcuta",
                active=True,
            )
            .order_by("pk")
            .first()
        )

        if route is None:
            route = Route.objects.create(
                origin="Pamplona",
                destination="Cúcuta",
                duration_minutes=120,
            )
            action = "Ruta creada"
        else:
            action = "Ruta existente"

        self.stdout.write(self.style.SUCCESS(f"{action}: {route} (ID {route.pk})"))
        bus, bus_created = Bus.objects.get_or_create(
            plate="DEM001",
            defaults={
                "model": "Bus de demostración",
                "capacity": 20,
            },
        )

        # El documento del conductor ahora es estrictamente numérico; se migra el valor anterior.
        driver = Driver.objects.filter(document__in=[DEMO_DRIVER_DOCUMENT, "DEMO-001"]).first()
        driver_created = driver is None
        if driver is None:
            driver = Driver.objects.create(
                document=DEMO_DRIVER_DOCUMENT,
                name="Conductor de demostración",
                license_number="C2-12345678",
                phone="3000000003",
            )
        elif driver.document != DEMO_DRIVER_DOCUMENT:
            driver.document = DEMO_DRIVER_DOCUMENT
            driver.save(update_fields=["document", "updated_at"])

        bus_action = "creado" if bus_created else "existente"
        driver_action = "creado" if driver_created else "existente"

        self.stdout.write(f"Bus {bus_action}: {bus.plate}, {bus.capacity} sillas (ID {bus.pk})")
        self.stdout.write(f"Conductor {driver_action}: {driver.name} (ID {driver.pk})")

        # Obtener el modelo de usuarios
        User = get_user_model()

        # Leer las contraseñas desde las variables de entorno
        admin_password = os.getenv("DEMO_ADMIN_PASSWORD")
        client_password = os.getenv("DEMO_CLIENT_PASSWORD")

        if not admin_password or not client_password:
            raise CommandError("Configura las contraseñas de demostración en .env.")

        # Crear o reutilizar el administrador de demostración
        actor = User.objects.filter(email="admin@viaandina.example").first()

        if actor is None:
            actor = User.objects.create_superuser(
                email="admin@viaandina.example",
                password=admin_password,
                name="Administrador Demo",
                document_type="CITIZEN_ID",
                document="1000000001",
                phone="3000000001",
            )
            admin_action = "creado"
        else:
            admin_action = "existente"

        if not actor.is_active or not actor.is_staff or not actor.is_superuser:
            raise CommandError("El administrador demo no tiene los permisos requeridos.")

        # Crear o reutilizar el cliente de demostración
        client = User.objects.filter(email="cliente@viaandina.example").first()

        if client is None:
            client = User.objects.create_user(
                email="cliente@viaandina.example",
                password=client_password,
                name="Cliente Demo",
                document_type="CITIZEN_ID",
                document="1000000002",
                phone="3000000002",
            )
            client_action = "creado"
        else:
            client_action = "existente"

        if not client.is_active or client.is_staff or client.is_superuser:
            raise CommandError("El cliente demo no tiene los permisos requeridos.")

        self.stdout.write(f"Administrador {admin_action}: {actor.email}")

        self.stdout.write(f"Cliente {client_action}: {client.email}")

        # Buscar un viaje de demostración futuro
        trip = (
            Trip.objects.filter(
                route=route,
                bus=bus,
                driver=driver,
                price=Decimal("35000.00"),
                departure__gt=timezone.now(),
                cancelled=False,
            )
            .order_by("departure")
            .first()
        )

        if trip is None:
            # Programar la salida para mañana a las 8:00 AM
            departure = (timezone.localtime() + timedelta(days=1)).replace(
                hour=8,
                minute=0,
                second=0,
                microsecond=0,
            )

            arrival = departure + timedelta(minutes=route.duration_minutes)

            trip = Trip(
                route=route,
                bus=bus,
                driver=driver,
                departure=departure,
                arrival=arrival,
                price=Decimal("35000.00"),
            )

            trip = save_trip(actor, trip)
            action = "Viaje creado"
        else:
            action = "Viaje existente"

        self.stdout.write(self.style.SUCCESS(f"{action}: {trip} (ID {trip.pk})"))

        self.stdout.write(f"Precio por pasajero: ${trip.price} COP")
