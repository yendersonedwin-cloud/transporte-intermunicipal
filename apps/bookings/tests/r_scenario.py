"""Datos de ejemplo R1 para las pruebas de compra y reservas.

El plan de actividades pide dos clientes, un administrador, un bus de 20
sillas y un viaje futuro Pamplona–Cúcuta a $35.000 COP.
"""

from datetime import timedelta

from django.utils import timezone

from apps.accounts.models import User
from apps.routes.models import Bus, Driver, Route, Trip
from apps.routes.services import save_trip

CLIENT_A_EMAIL = "cliente.ana@viaandina.example"
CLIENT_B_EMAIL = "cliente.bruno@viaandina.example"
ADMIN_EMAIL = "admin.r1@viaandina.example"
ROUTE_ORIGIN = "Pamplona"
ROUTE_DESTINATION = "Cúcuta"
BUS_PLATE = "R1VA020"
BUS_CAPACITY = 20
TRIP_PRICE = 35000
PASSWORD = "Demo-Reservas-R1"


def passenger(number, name=None):
    """Asocia una identidad ficticia a un número de silla.

    Args:
        number: Número de silla del bus.
        name: Nombre visible; si se omite se deriva del número.

    Returns:
        Diccionario listo para reserve().
    """
    return {
        "number": number,
        "name": name or f"Pasajero {number}",
        "document_type": "CITIZEN_ID",
        "document": f"1000{number:03d}",
    }


def build_r1_catalog():
    """Crea el catálogo y las cuentas que el plan R1 comparte con P, D y B.

    Returns:
        Diccionario con administrador, clientes, recursos y el viaje futuro.
    """
    admin = User.objects.create_user(
        ADMIN_EMAIL,
        password=PASSWORD,
        name="Administrador R1",
        is_staff=True,
        document_type="CITIZEN_ID",
        document="900000001",
        phone="3100000001",
    )
    client_a = User.objects.create_user(
        CLIENT_A_EMAIL,
        password=PASSWORD,
        name="Ana Cliente",
        document_type="CITIZEN_ID",
        document="100000001",
        phone="3100000002",
    )
    client_b = User.objects.create_user(
        CLIENT_B_EMAIL,
        password=PASSWORD,
        name="Bruno Cliente",
        document_type="CITIZEN_ID",
        document="100000002",
        phone="3100000003",
    )
    route = Route.objects.create(
        origin=ROUTE_ORIGIN,
        destination=ROUTE_DESTINATION,
        duration_minutes=120,
    )
    bus = Bus.objects.create(
        plate=BUS_PLATE,
        model="Marcopolo R1",
        capacity=BUS_CAPACITY,
    )
    driver = Driver.objects.create(
        name="Conductor R1",
        document="R1-DRV-001",
        license_number="LIC-R1-001",
        phone="3200000001",
    )
    start = timezone.now() + timedelta(days=2)
    trip = save_trip(
        admin,
        Trip(
            route=route,
            bus=bus,
            driver=driver,
            departure=start,
            arrival=start + timedelta(hours=2),
            price=TRIP_PRICE,
        ),
    )
    return {
        "admin": admin,
        "client_a": client_a,
        "client_b": client_b,
        "route": route,
        "bus": bus,
        "driver": driver,
        "trip": trip,
        "expected": {
            "origin": ROUTE_ORIGIN,
            "destination": ROUTE_DESTINATION,
            "capacity": BUS_CAPACITY,
            "price": TRIP_PRICE,
            "clients": [CLIENT_A_EMAIL, CLIENT_B_EMAIL],
            "admin": ADMIN_EMAIL,
        },
    }
