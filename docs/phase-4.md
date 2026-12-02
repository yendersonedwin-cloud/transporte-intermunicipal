# Fase 4 · Reservas

En Windows, desde la carpeta de manage.py, ejecuta con PowerShell:

```powershell
$python = "..\.venv\Scripts\python.exe"
& $python -m pytest -q
& $python manage.py migrate
& $python manage.py runserver
```

La batería predeterminada usa SQLite. La prueba simultánea necesita PostgreSQL y se omite en SQLite. Para probar concurrencia, configura TEST_DATABASE_URL apuntando a un servidor PostgreSQL de pruebas cuyo usuario pueda crear la base temporal de pytest.

## Demostración

Busca un viaje futuro en la página de inicio y pulsa **Elegir sillas**. Inicia sesión, marca las sillas 5 y 6, pulsa **Continuar** y completa un formulario por pasajero. La selección en pantalla se convierte en reserva al pulsar **Confirmar reserva**. La tarifa se toma del viaje y el contador aparece en el resumen. La retención dura hasta diez minutos o hasta la salida si el bus parte antes. Una segunda cuenta que abra el mapa verá las sillas reservadas. Al vencer el plazo, volver a consultar el mapa o intentar reservar libera las sillas. El procesamiento periódico y el pago corresponden a sus fases posteriores.

## Revisión en pareja

Backend: revisar reserve() en apps/bookings/services.py, la transacción, el bloqueo de filas del viaje y el índice único condicional de SeatReservation. Interfaz: revisar views.py, templates/bookings y static/bookings. Confirmar que el total responde al elegir y quitar sillas, que dos pasajeros viajan en sillas diferentes y que una compra ajena no se puede consultar.

## API

Las rutas de esta fase requieren autenticación. GET /api/v1/trips/{id}/seats/ entrega número y estado. POST /api/v1/purchases/ recibe trip y una lista passengers, con number, name, document_type y document. El servidor devuelve 201 al reservar y 409 si una silla está ocupada. GET /api/v1/purchases/{id}/ devuelve el resumen al titular.
