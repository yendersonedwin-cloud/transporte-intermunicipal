# Vía Andina · Entrega de correcciones (Rol R)

## Alcance y referencia del código

Se aplicaron al proyecto del ZIP las correcciones de formularios de documentos, rutas y viajes solicitadas para Rol R. También se separó la implementación duplicada de reintento de pagos, siguiendo la indicación de que Aura la conserve en el PR #14.

El ZIP original sí incluye metadatos Git. En ellos, la copia está en `test/r2-full-trip` con `HEAD` `7a960f54380055610fa3f78b4f04a9e76a756969`; la referencia `origin/develop` incluida apunta a `2c2e2fc0b473c12af9b30f437a0070793eeefdb1`. Se compararon esas referencias locales archivadas; no se consultó el estado remoto actual de GitHub. El checklist recibido menciona `b5d07a1`, distinto al `HEAD` almacenado en el ZIP. No se creó commit ni se actualizó/publicó el PR remoto.

## Cambios implementados

### Rol R: documentos, rutas y viajes

- **Documentos:** la validación depende del tipo elegido. Cédula y tarjeta de identidad aceptan solo dígitos; pasaporte admite letras y números, por ejemplo `AB123456`. Los valores permanecen como texto para conservar ceros iniciales. Se aplicó en registro, pasajeros web/API y validación de modelo. El JavaScript actualiza los atributos del campo al cambiar el tipo.
- **Viajes:** el formulario solicita fecha y hora separadas para salida y llegada, compara los instantes completos en la zona horaria activa del proyecto y preserva ambas fechas al editar. La sugerencia de llegada contempla el cruce de medianoche. Se mantienen las reglas de conflicto vigentes y se permiten despachos contiguos.
- **Duración de ruta:** se ingresan horas y minutos enteros; los minutos deben estar entre 0 y 59 y el total debe ser positivo. El almacenamiento sigue siendo en minutos.
- **Migraciones Rol R:** `apps/accounts/migrations/0003_alter_user_document.py` y `apps/bookings/migrations/0004_alter_passenger_document.py`. No se añadió una conversión que altere los documentos ya guardados.
- **Pruebas:** se añadieron casos de pasaporte, ceros iniciales, rechazo de letras en documentos numéricos, API, duración, viajes nocturnos, edición, conflictos de bus/conductor y despachos contiguos.

### Separación del PR #13 frente al PR #14 de Aura

- Se retiró `apps/payments/migrations/0002_alter_payment_purchase_and_more.py`, que cambiaba `Payment.purchase` de `OneToOneField` a `ForeignKey` y permitía múltiples intentos.
- Se devolvieron `apps/payments/models.py`, `services.py`, `views.py`, `templates/payments/checkout.html` y `tests/test_checkout.py` a la versión de `develop` almacenada en el ZIP. En el PR #13 local ya no queda implementado el reintento de pago ni una migración paralela para esa función. Aura debe conservar esa implementación y su migración en el PR #14.
- Se conservan **Mis reservas pendientes**, la cancelación de reservas y su vencimiento original. El enlace **Continuar al pago** usa `payment-checkout` con el `purchase.pk` de la tarjeta, de modo que pasa a la pantalla de Aura la misma reserva. `apps/bookings/tests/test_pending_reservations.py::test_pending_page_links_to_payment_and_cancel` comprueba el ID de compra en el enlace y la opción de cancelar.
- Se mantuvo el ajuste de presentación independiente en `apps/payments/templates/payments/tickets.html`; no implementa reintentos ni altera el modelo/servicio de pagos.

La recuperación y el reintento después de un rechazo dependen de que esté presente la versión de Aura del PR #14. No se afirma que ese flujo conjunto ya haya sido probado. En particular, debe confirmarse que el rechazo deja vigentes la misma reserva, sillas y vencimiento para que el titular vuelva desde **Mis reservas pendientes** y continúe el pago.

No se extendió la regla documental al conductor: su formulario no ofrece selector de tipo y el formato está pendiente de acuerdo con Yenderson. Tampoco se cambió la decisión pendiente sobre viajes más cortos que la duración estimada.

## Verificaciones realizadas después de separar el reintento

Entorno Sandbox, Python 3.12, Django 5.2 y SQLite:

| Comando / comprobación | Resultado |
| --- | --- |
| `python3 -m pytest -q -ra` | **85 aprobadas, 4 omitidas** |
| `python3 -m ruff check .` | Aprobado |
| `python3 -m black --check .` | Aprobado |
| `python3 -m isort --check-only .` | Aprobado |
| `python3 manage.py makemigrations --check --dry-run` | Aprobado; no detectó cambios de modelos pendientes |
| `python3 manage.py check` | Aprobado |
| Inspección puntual del registro en navegador Sandbox | En Pasaporte se comprobó `AB123456` sin patrón numérico; al volver a Cédula reapareció `[0-9]+` y el navegador rechazó el valor. |

Las cuatro omisiones de pytest: una prueba de competencia por asiento y dos pruebas de pagos/reservas requieren bloqueos de fila de PostgreSQL; la cuarta requiere recorrido visual celular/computador con W2 y navegador. Los casos HTTP y de assets sí se ejecutaron. La inspección visual autenticada de edición de duración y viaje nocturno no se completó; el acceso demo no fue aceptado. No se adjuntan capturas de **Mis reservas pendientes** ni del viaje que llega al día siguiente porque no se obtuvieron.

## Pendientes antes de solicitar revisión o merge

1. Ejecutar la suite en PostgreSQL y Docker con el código final; no estaban disponibles en este entorno.
2. Coordinar con Aura la aplicación de una sola migración de reintento en PR #14 y probar ambos cambios juntos. Recorrer con reloj controlado: rechazo, salida y regreso a **Mis reservas pendientes**, misma reserva/silla/vencimiento, reintento y pago aprobado; comprobar también cancelación y vencimiento. Acordar y documentar los commits realmente probados.
3. Acordar con Yenderson el formato del documento del conductor y si se debe advertir o bloquear un viaje más corto que la duración estimada.
4. Completar el recorrido visual de 2 h 30 min (guarda 150 minutos), su edición, 45 min, rechazo de 0 h 0 min y 1 h 60 min; revisar viaje 23:30–01:00 del día siguiente y conflictos de bus/conductor.
5. Obtener las capturas de **Mis reservas pendientes** y del viaje con llegada al día siguiente. Revisar diff, rama y estado actual del PR en GitHub; enlazar los PR relacionados.

## Aplicación

Desde la raíz del proyecto, en un entorno virtual compatible con los requisitos del repositorio:

```bash
python manage.py migrate
python manage.py check
python -m pytest -q -ra
```

La carpeta `.venv` del ZIP recibido pertenecía a Windows y no se usó. El paquete de entrega excluye `.env`, `.venv`, `.git`, cachés y bytecode; configura tus propios secretos y base de datos antes de ejecutar la aplicación.


## Parche puntual para la rama archivada del PR #13

El archivo `docs/PR13_separacion_reintento_pagos.patch` revierte únicamente los cambios duplicados de pagos descritos arriba y elimina `apps/payments/migrations/0002_alter_payment_purchase_and_more.py`. Se comprobó con `git apply --check` y se aplicó en una copia limpia de la referencia archivada `test/r2-full-trip` (`7a960f5`). Antes de usarlo en tu repositorio, confirma que el PR sigue basado en esa versión:

```bash
git status --short
git rev-parse --short HEAD
git apply --check docs/PR13_separacion_reintento_pagos.patch
git apply docs/PR13_separacion_reintento_pagos.patch
```

Si `git apply --check` falla o el HEAD actual es distinto, no fuerces el parche; revisa el diff contra la rama vigente. El parche no hace commit ni push.
