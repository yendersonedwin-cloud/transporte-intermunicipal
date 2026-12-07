

## Separación de responsabilidades según la revisión recibida

Para evitar implementar dos veces la misma lógica: **Aura conserva en el PR #14 el reintento de pago y su migración**. Lizeth mantiene en el PR #13 **Mis reservas pendientes**, la cancelación y el enlace **Continuar al pago**. Ese enlace debe abrir `payment-checkout` con el `purchase.pk` de la propia reserva; no debe crear otra compra ni cambiar la silla o el vencimiento.

### Criterios de la prueba conjunta

Con ambos PR presentes en la misma base de código y una reserva de demostración:

1. Anotar el identificador de reserva, la silla y `expires_at` al crearla.
2. Simular rechazo de pago. Verificar que la compra permanece pendiente, la misma silla sigue apartada y `expires_at` no cambia.
3. Salir de checkout, volver a **Mis reservas pendientes** y comprobar que aparece el mismo `purchase.pk`, la misma silla y el tiempo restante real (por ejemplo, alrededor de 8 minutos si han pasado 2).
4. Pulsar **Continuar al pago** y comprobar que la URL de checkout sigue usando ese mismo `purchase.pk`; aprobar el reintento antes del vencimiento y verificar un pago aprobado y un tiquete por pasajero.
5. Probar aparte una cancelación y un vencimiento: el enlace anterior no debe confirmar pago y las sillas liberadas deben poder reservarse por otro cliente.

El código y las pruebas locales de Rol R comprueban el enlace con el mismo ID y la gestión de pendientes/cancelación. La secuencia conjunta anterior queda **pendiente de ejecución con la implementación de Aura del PR #14**; no se declara aprobada hasta anotar los commits probados y el resultado de cada paso.
