# Phase 6 — Automatic Reservation Expiration

## Responsable

Viviana Marcela Jiménez Rojas

## Actividad

W1 — Ejecución automática del vencimiento de reservas.

## Objetivo

Automatizar la liberación de las sillas asociadas a compras pendientes vencidas, sin depender de que los usuarios consulten el mapa de disponibilidad.

## Tecnologías utilizadas

- Django 5.2
- Python 3.12
- Celery
- Celery Beat
- Redis
- PostgreSQL
- Pytest

## Arquitectura

Celery Beat programa una tarea periódica cada 30 segundos. Redis actúa como intermediario de mensajes y Celery Worker ejecuta la tarea.

La tarea identifica los viajes con compras pendientes vencidas y reutiliza los servicios `refresh_trip()` y `expire_locked()` para aplicar las reglas de negocio bajo el bloqueo transaccional del viaje.

No se duplican las reglas de vencimiento ni se requieren nuevas tablas o migraciones.

## Variables de entorno

```env
CELERY_BROKER_URL=redis://localhost:6379/0
RESERVATION_EXPIRATION_INTERVAL_SECONDS=30
```

La dirección del broker puede adaptarse al entorno de despliegue.

## Ejecución

Con PostgreSQL y Redis activos y las dependencias instaladas, ejecutar los siguientes procesos en terminales independientes desde la raíz del proyecto.

### Django

```bash
python manage.py runserver
```

### Celery Worker

```bash
python -m celery -A config worker --loglevel=INFO --concurrency=2
```

### Celery Beat

```bash
python -m celery -A config beat --loglevel=INFO
```

Solo debe existir una instancia de Beat encargada de esta programación.

Para el desarrollo local en Windows se utilizó Ubuntu mediante WSL2 para ejecutar Redis, Worker y Beat. El entorno definitivo de Docker Compose será coordinado con el responsable de backend e integración.

## Pruebas automatizadas

Se añadieron cinco casos:

1. Liberación de reservas vencidas.
2. Conservación de reservas vigentes.
3. Protección de compras pagadas.
4. Idempotencia de la tarea.
5. Procesamiento de múltiples viajes.

Ejecutar:

```bash
python -m pytest apps/bookings/tests/test_tasks.py -v
python -m pytest -q -rs
```

Resultados obtenidos:

- 5 pruebas nuevas exitosas.
- 37 pruebas exitosas en la suite completa.
- 2 pruebas omitidas porque requieren bloqueos de fila de PostgreSQL.
- 0 pruebas fallidas.

## Validación funcional en PostgreSQL

| Escenario | Estado inicial | Estado final |
|---|---|---|
| Reserva vencida | PENDING / HELD | EXPIRED / RELEASED |
| Reserva vigente | PENDING / HELD | PENDING / HELD |
| Compra pagada | CONFIRMED / SOLD | CONFIRMED / SOLD |

Los estados se consultaron directamente mediante Django Shell antes y después de la ejecución de la tarea periódica.

Las consultas posteriores conservaron los estados esperados.

## Integración con el equipo

El responsable de backend deberá integrar los procesos Worker y Beat y el servicio Redis en el entorno de Docker Compose.

El responsable de pruebas de reservas deberá reproducir el caso R3 y registrar las evidencias correspondientes.

Las pruebas de concurrencia en PostgreSQL quedan pendientes de validación integral.