# Vía Andina — Sistema de transporte intermunicipal

Proyecto académico para consultar viajes, comprar tiquetes y gestionar despachos. Una persona puede comprar para varios pasajeros y cancelar cada tiquete por separado.

**Estado del proyecto.** Fase 1 validada con Python 3.12 y Django 5.2. La prueba de `GET /health/` responde con `{"status": "ok"}`. La conexión a PostgreSQL queda pendiente de verificación. El siguiente hito es iniciar sesión con correo.

## Inicio rápido en Windows con PowerShell

Abre PowerShell en la carpeta que contiene `manage.py`. Si ya creaste el entorno `.venv` en la carpeta superior, usa ese mismo Python:

```powershell
$python = "..\.venv\Scripts\python.exe"
```

Para una instalación nueva con Python 3.12, crea el entorno dentro de la carpeta del proyecto y selecciona su ejecutable:

```powershell
py -3.12 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
```

Con el ejecutable elegido, instala las dependencias y comprueba la fase 1:

```powershell
& $python -m pip install -r requirements-dev.txt
& $python manage.py check --settings=config.settings.test
& $python manage.py test apps.core --settings=config.settings.test
```

La prueba usa SQLite en memoria. El resultado esperado es `Ran 1 test` y `OK`.

Para el desarrollo con PostgreSQL, copia `.env.example` a `.env` y configura `DATABASE_URL` con los datos de tu instalación local. La fase 2 incorporará el usuario personalizado y sus primeras migraciones.

## Alcance y reglas del servicio

- Consulta pública por origen, destino y fecha. Solo el cliente autenticado puede comprar y únicamente el titular puede cancelar sus tiquetes.
- Cada compra reúne entre uno y cinco pasajeros del mismo viaje. Se registra nombre, documento y silla de cada persona.
- Una silla admite una ocupación vigente por viaje. La reserva vence a los diez minutos. Se emite un tiquete por pasajero tras la confirmación del pago y con reserva vigente.
- La pasarela simulada representa la validación externa de tarjeta o PSE. Un rechazo libera las sillas.
- Al cancelar antes de la salida se devuelve el 90 % si faltan más de 24 horas, el 50 % si faltan entre 2 y 24 horas inclusive y el 0 % si faltan menos de 2 horas.
- El administrador programa un bus y un conductor por viaje. Ambos deben estar libres durante todo el recorrido.

## Arquitectura y entregas

| Fase | Módulo o entrega | Resultado previsto |
|---|---|---|
| 1 | `config/` y `apps/core/` | Base Django y prueba de disponibilidad verificadas |
| 2 | `accounts` | Registro, ingreso y recuperación de acceso |
| 3 | `routes` | Despachos y consulta pública de horarios |
| 4 | `bookings` | Pasajeros, mapa de sillas y reservas temporales |
| 5 | `payments` | Pago simulado, emisión de tiquetes, cancelación y reembolso |
| 6 | Celery y Redis | Liberación automática de reservas vencidas |
| 7 | Plantillas Django y Bootstrap | Recorrido del cliente y panel del administrador |
| 8 | Pruebas de integración | Verificar permisos, concurrencia y límites de tiempo |
| 9 | Docker y documentación | Instalación reproducible y demostración académica |

## Equipo y participación

El equipo académico tiene cinco integrantes. Dos personas desarrollan la aplicación y se alternan en la revisión. Cada fase identifica a quien implementa, quien verifica y quien prepara la explicación. El registro distingue las tareas propuestas de los aportes realizados.

[Guía de contribución](CONTRIBUTING.md) · [Registro de aportes](docs/contributions.md)

## Organización

config/settings separa los ajustes comunes, desarrollo, producción y pruebas. apps/core contiene la base abstracta de auditoría y la paginación de la API. Cada dominio incorporará sus servicios de escritura y selectores de lectura al implementarse. Los permisos por rol y titularidad se incorporan junto con los modelos correspondientes.

## Convenciones

Los identificadores están en inglés. Los textos visibles y las docstrings están en español. En cada servicio se documentan las condiciones del negocio y, cuando corresponda, Args, Returns y Raises. Ruff revisa las docstrings, isort ordena importaciones y Black aplica el formato. Para usar los hooks activa el entorno y ejecuta pre-commit install dentro del repositorio Git.

## Entornos

Desarrollo usa config.settings.dev, correo en consola y PostgreSQL. Las pruebas usan config.settings.test y SQLite en memoria por defecto. TEST_DATABASE_URL permite probar con PostgreSQL. La producción usa config.settings.prod y requiere SECRET_KEY, ALLOWED_HOSTS, DATABASE_URL y DEFAULT_FROM_EMAIL. RESERVATION_TTL_MINUTES define el plazo de reserva en minutos y toma 10 por defecto.
