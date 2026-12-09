# Fase 5 · Pagos simulados y tiquetes

## Instalación en Windows

Copia los cambios sobre tu carpeta transport de la fase 4. En la terminal abierta junto a manage.py:

```powershell
$python = "..\.venv\Scripts\python.exe"
& $python -m pytest -q
& $python manage.py migrate
& $python manage.py runserver
```

## Demostración con dos pasajeros

1. Busca una salida futura, selecciona dos sillas, registra ambos pasajeros y confirma la reserva.
2. Antes del vencimiento, pulsa **Continuar al pago**, selecciona tarjeta o PSE y confirma. La pasarela simula el pago. No se introducen datos bancarios.
3. Abre **Mis tiquetes**. Cada pasajero tiene su número de tiquete y su silla, y el mapa muestra ambas sillas ocupadas.
4. Pulsa **Cancelar tiquete** en uno de ellos. Revisa la devolución calculada sobre el precio individual y confirma. El otro tiquete sigue vigente. El mapa libera solo la silla cancelada.
5. Para simular un pago rechazado, agrega FAKE_REJECT_METHODS=CARD a tu archivo .env local y reinicia el servidor. Intenta pagar una compra nueva con tarjeta. Debe quedar rechazada y liberar sus sillas. Con esa configuración PSE sigue aprobando. Quita la línea y reinicia para volver a aprobar ambos métodos.

## Reglas y pruebas

Un pago por compra y un tiquete por reserva. Una confirmación repetida devuelve el resultado original. PostgreSQL serializa las confirmaciones concurrentes. Solo el titular puede ver y cancelar sus tiquetes. Si falta más de un día se devuelve el 90 %; entre 2 y 24 horas inclusive, el 50 %; con menos de 2 horas, el 0 %. Desde la salida se impide la cancelación. El servidor recalcula el importe y pide revisar otro porcentaje si el plazo cambió.

## Revisión en pareja

Backend: seguir pay() y cancel() en apps/payments/services.py y los métodos del adaptador en gateway.py. Interfaz: seguir el recorrido desde bookings/detail.html hasta checkout.html, tickets.html y cancel.html. La evidencia de la demostración puede registrar las dos sillas, el monto pagado y el monto devuelto.

## API de sesión o JWT

POST /api/v1/purchases/{id}/payment/ recibe method (CARD o PSE). GET /api/v1/tickets/ lista los tiquetes propios. GET /api/v1/tickets/{id}/cancellation/ muestra porcentaje y monto; POST en la misma dirección recibe percentage y reason opcional. Un pago rechazado devuelve 402; una reserva vencida devuelve 410.
