# Observaciones y propuestas de mejora — Pruebas de interfaz (Vía Andina)

**Rol:** Pruebas de compra y reservas (R)  
**Contexto:** Validación manual de interfaz y flujos en entorno local (PostgreSQL 17 / Django).

---

## 1. Duración estimada de ruta en horas en lugar de minutos
- **Campo / Pantalla:** Formulario de ruta — `Duración estimada en minutos`
- **Observación:** Actualmente la duración estimada se solicita en minutos, pero para rutas intermunicipales resulta más práctico y claro expresarla en horas.
- **Propuesta de cambio:** Cambiar la unidad y etiqueta a **horas** (o permitir ingresar/visualizar la duración en horas, manteniendo consistencia con la hora de llegada calculada o configurada).

## 2. Validación estrictamente numérica en el campo `Documento`
- **Campo / Pantalla:** Formulario con campo `Documento`
- **Observación:** El campo permite ingresar texto o caracteres no numéricos (por ejemplo, `"No tiene"`).
- **Propuesta de cambio:** Restringir el campo para que acepte **únicamente caracteres numéricos** (y validar tanto en frontend como en backend).

## 3. Aclaración sobre el campo `Licencia`
- **Campo / Pantalla:** Formulario con campo `Licencia` (junto a `Activo`)
- **Observación:** No está claro a qué corresponde exactamente este campo en el formulario ni qué formato o valor espera.
- **Propuesta de cambio:** Definir explícitamente a qué hace referencia (por ejemplo, licencia de conducción del conductor u otro dato del registro) y añadir texto de ayuda o etiqueta clara en la interfaz.

## 4. Simplificación del formato de hora a 24 horas para rutas diarias
- **Campo / Pantalla:** Formulario de programación de viaje — `Salida` (y campos de fecha/hora)
- **Observación:** El formato completo de fecha y hora (`AAAA-MM-DD HH:MM:SS`) resulta engorroso de digitar manualmente, dado que las rutas se manejan de forma diaria.
- **Propuesta de cambio:** Usar un formato más sencillo de **24 horas** (por ejemplo, `HH:MM`, como `07:30`) para facilitar la carga de horarios.

## 5. Rediseño de programación para evitar redundancia de fechas en viajes diarios
- **Pantalla / Vista:** Programación y tarjeta de viaje (ej. `Pamplona -> Bucaramanga`, `Salida 07:30 -> Llegada 10:30`, `07/12/2026`)
- **Observación:** Al programarse para un único día, repetir la fecha tanto en salida como en llegada y en cada viaje genera redundancia y no debería diferir el día en trayectos diarios simples.
- **Propuesta de cambio:** Evaluar estructurar una tabla/horario base con las horas de salida y llegada y asociar los días programados sobre esa base, reduciendo datos repetidos en la interfaz.

---

## 6. Actualización de Pruebas Automatizadas (`test/r2-full-trip`)

**Último commit registrado:** `test(bookings): add full bus seat availability case (R2-04)`

### Nuevos archivos agregados en `apps/bookings/tests/`
- **`apps/bookings/tests/r_scenario.py`**: Escenario base compartido para las pruebas de flujo completo (`R1`–`R4`).
- **`apps/bookings/tests/test_r1_fixtures.py`**: Pruebas de inicialización de datos base y *fixtures* del escenario de viaje (`R1`).
- **`apps/bookings/tests/test_r2_capacity.py`**: Pruebas de disponibilidad y capacidad de asientos en el bus, incluyendo el caso de bus lleno (`R2-04`: *full bus seat availability case*).
- **`apps/bookings/tests/test_r3_expiration.py`**: Pruebas de expiración de reservas temporales (`R3`).
- **`apps/bookings/tests/test_r4_interface.py`**: Pruebas de interfaz y flujo de usuario para el proceso completo de reserva (`R4`).

### Archivos existentes de pruebas en el repositorio
- **`apps/bookings/tests/conftest.py`**: Configuración y *fixtures* de `pytest` para reservas.
- **`apps/bookings/tests/test_reservations.py`**: Pruebas unitarias y de integración de reglas de negocio de reservas.
- **`apps/bookings/tests/test_tasks.py`**: Pruebas de tareas asíncronas (Celery) asociadas a reservas.
- **`apps/accounts/tests/test_access.py`**: Pruebas de autenticación, permisos y control de acceso.
- **`apps/payments/tests/test_checkout.py`**: Pruebas del flujo de pago y generación de tiquetes.
- **`apps/routes/tests/test_dispatch.py`**: Pruebas de despacho, programación de rutas y validación de solapamientos.
- **`apps/routes/tests/test_search_home.py`**: Pruebas de búsqueda de rutas en la vista principal.
- **`apps/core/test_health.py`**: Verificación de estado (*healthcheck*) de la aplicación.
---

## 7. Estado de implementación (Rol R)

| # | Propuesta | Estado | Dónde |
| --- | --- | --- | --- |
| 1 | Duración de ruta en horas | Implementado. Se captura en horas (`2` o `2.5`) y se guarda en minutos internos; se muestra como `2 h 30 min` en catálogo, portada y tiquetes. | `routes/forms.py` (`RouteForm`), `routes/models.py` (`format_duration`), `routes/views.py`, `search.html`, `board.html` |
| 2 | `Documento` solo numérico | Implementado en frontend (`inputmode`, `pattern`, JS) y backend (`\A[0-9]+\Z`, sin dígitos Unicode ni salto de línea final) para usuario, pasajero (web y API) y conductor. | `core/validators.py` y migraciones `accounts/0002`, `bookings/0003`, `routes/0002` |
| 3 | Aclarar `Licencia` | Implementado: etiqueta «Número de licencia de conducción» con ayuda y ejemplo (`C2-12345678`). | `routes/forms.py` (`DriverForm`), `routes/models.py` |
| 4 | Hora en 24 h (`HH:MM`) | Implementado con selector `type="time"` y formatos `HH:MM`. | `routes/forms.py` |
| 5 | Sin fechas redundantes | Implementado: `TripSchedule` (horario base diario) + «Programar días» sobre un rango; la fecha se muestra una sola vez y la de llegada solo si cambia de día. | `routes/models.py`, `routes/services.py`, `schedule_assign.html` |

Pruebas añadidas en esta rama: `apps/bookings/tests/test_pending_reservations.py`, `apps/core/test_validators.py` y casos en `apps/routes/tests/` y `apps/accounts/tests/`.
