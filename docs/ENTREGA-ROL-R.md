# Vía Andina · Entrega Rol R (Compras y reservas)

## Cómo aplicar (sobre tu último commit de `test/r2-full-trip`)

Tu árbol actual tiene cambios **sin commit** de Antigravity (incluidos los de `payments/`). Este parche los reemplaza, así que parte de un árbol limpio:

```bash
git stash push -u -m "antigravity-original"      # respaldo; no pierdes nada
git apply --ignore-whitespace via-andina-rol-r.patch   # --ignore-whitespace por los CRLF de Windows
python -m ruff check .
python -m black --check .
python manage.py makemigrations --check --dry-run
python -m pytest -v        # con TEST_DATABASE_URL de PostgreSQL para la prueba de concurrencia
git switch -c feature/reservas-pendientes-rol-r && git add -A && git commit -m "feat(bookings): reservas pendientes, validaciones y horarios diarios (Rol R)"
```

Alternativa sin parche: descomprime `rol-r-archivos-completos.zip` encima del repo y luego
`git checkout HEAD -- apps/payments/models.py apps/payments/services.py apps/payments/views.py apps/payments/templates/payments/checkout.html apps/payments/tests/test_checkout.py`
y borra `apps/payments/migrations/0002_alter_payment_purchase_and_more.py`.

> **Estado de validación: NO ejecutado.** El entorno donde se preparó esta entrega no tiene Django, pytest ni ruff ni red.
> Se verificó: sintaxis de los 28 `.py` tocados, imports sin uso, docstrings (regla D), balance de etiquetas de plantilla,
> coherencia modelo↔migración a mano y que el parche aplica limpio. Falta correr los 4 comandos de arriba.

## Contrato Rol R ↔ Rol P (sin cambios de código en payments)

| Sentido | Contrato |
| --- | --- |
| R → P (Continuar al pago) | Enlace `{% url 'payment-checkout' purchase.pk %}` = `/payments/purchases/<id>/`. El identificador es el `pk` de la `Purchase`. Ya existe en `develop`. |
| P → R (volver a pendientes) | `{% url 'booking-pending-list' %}` = `/bookings/pending/`. |
| Estado y vencimiento reales | Servidor: `bookings.selectors.own_purchase(owner, pk)` (refresca vencimientos y filtra por titular); API `GET /api/v1/purchases/<id>/` y `GET /api/v1/purchases/pending/` devuelven `status`, `expires_at` y `remaining_seconds`. `expires_at` nunca se modifica después de `reserve()`. |

### Para Aura (traspaso)
- `aura-handoff-payments.patch` contiene lo que Antigravity había escrito en `payments/` (FK + restricción única parcial, migración `0002`, reintento sobre la misma reserva, vistas, plantillas y pruebas). Es de ella: puede usarlo como base o descartarlo. Ojo: cambia `Payment.purchase` de `OneToOne` a `ForeignKey` y tiene migración `payments/0002` → coordinar para no generar dos `0002`.
- Con `develop` actual un pago rechazado libera las sillas y deja la compra en `REJECTED`; por eso el paso 2 de la prueba conjunta fallará hasta que entre el PR de Aura (esperado).
- Sugerencia de una línea para su `checkout.html` (enlace de regreso): `<a class="booking-back" href="{% url 'booking-pending-list' %}">Mis reservas pendientes</a>`.
- Toqué una sola línea en `payments/templates/payments/tickets.html` (muestra `duration_display` en horas y no repite la fecha de llegada): conflicto trivial si ella edita ese archivo.

## Checklist manual (≈10 min, `make up && make seed`)

**Rol R solo (sobre `develop` + esta rama)**
1. Cliente: reservar silla 5 → ver «Tiempo restante» y hora de vencimiento; anotarla.
2. Ir a **Buscar viajes** → menú **Mis reservas pendientes** (sin botón Atrás): misma reserva, mismo vencimiento, cuenta regresiva.
3. Otro cliente: la silla 5 aparece ocupada; intentar reservarla → mensaje de conflicto; su lista pendiente está vacía y `/bookings/purchases/<id>/` da 404.
4. Cancelar reserva (confirma que `next` externo se ignora) → silla 5 libre y otro cliente puede reservarla. Repetir cancelación → mensaje, sin cambios.
5. Reservar y esperar 10 min (o `RESERVATION_TTL_MINUTES=1`): sale de la lista, silla libre, botón de pago oculto.
6. Admin → Rutas: duración en horas (`2.5` → «2 h 30 min»). Conductores: `No tiene` rechazado, ayuda de licencia visible. Registro y pasajero: documento no numérico rechazado.
7. Admin → Viajes: fecha + `07:30`/`10:30`; Horarios base → **Programar días** (rango); la tarjeta pública muestra la fecha una sola vez.

**Prueba conjunta (cuando estén ambos PR en el mismo entorno)** — los 5 pasos de `Coordinacion_reservas_y_pagos.md`: reservar y anotar vencimiento → rechazo (`FAKE_REJECT_METHODS=CARD`) y sigue pendiente → volver por **Mis reservas pendientes** con el mismo vencimiento → pagar a tiempo: 1 pago confirmado, 1 tiquete por pasajero, silla ocupada → cancelar una y dejar vencer otra: enlace de pago anterior no cobra y otro cliente reserva.

## Descripción del PR → `develop`

**Rol R · Reservas pendientes, validaciones y programación diaria**

Qué incluye
- Vista **Mis reservas pendientes** (menú, inicio de cuenta, API `/api/v1/purchases/pending/`) con cuenta regresiva sobre el vencimiento original (10 min desde la creación), **Continuar al pago** y **Cancelar reserva** (`cancel_reservation`, transaccional, libera sillas).
- Documento estrictamente numérico (`\A[0-9]+\Z`) en usuario, pasajero (web y API) y conductor; frontend (`inputmode`, `pattern`, JS) y backend.
- Duración de ruta en horas; hora en 24 h (`HH:MM`); `TripSchedule` (horario base) + programar días sin repetir fechas; aclaración del campo licencia.
- Migraciones: `accounts/0002`, `bookings/0003`, `routes/0002`. Datos demo y escenario R1 con documentos numéricos.

Fuera de alcance (Rol P / Aura): reintento de pago, vigencia/duplicados al confirmar, bloqueo en `payments/`. **No se modifica lógica de pagos**; solo la línea de visualización de `tickets.html`. Contrato: `payment-checkout` (`/payments/purchases/<id>/`) ↔ `booking-pending-list`.

Pruebas
- Nuevas: `test_pending_reservations.py` (vigencia original, privacidad, silla bloqueada/liberada, vencimiento, cancelación idempotente, redirección segura, enlace de pago anterior), `core/test_validators.py`, casos en `routes` y `accounts`.
- Resultado local: _pegar aquí la salida de `pytest`, `ruff check` y `makemigrations --check`_.
- Manual: checklist R completada; prueba conjunta pendiente del PR de Aura.

Limitaciones conocidas: no admite viajes que crucen la medianoche (constraint `arrival > departure`); la prueba de concurrencia solo corre con PostgreSQL.
