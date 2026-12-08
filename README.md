# Vía Andina — Sistema de transporte intermunicipal

Sistema web académico para consultar viajes, comprar tiquetes,
gestionar reservas y administrar despachos de transporte intermunicipal.

El sistema permite comprar tiquetes para varios pasajeros en una misma
operación y cancelar cada tiquete de forma independiente.

## Estado del proyecto

Actualmente el proyecto cuenta con:

- Registro y autenticación de usuarios mediante correo electrónico.
- Administración de rutas, buses, conductores y viajes.
- Consulta de viajes por origen, destino y fecha.
- Selección de sillas y reservas temporales.
- Simulación de pagos mediante tarjeta y PSE.
- Emisión, cancelación y reembolso de tiquetes.
- Liberación automática de reservas vencidas.
- Entorno de desarrollo mediante Docker Compose.
- Comando de carga de datos de demostración.
- Makefile para simplificar las operaciones de desarrollo.
- 39 pruebas automatizadas superadas en la validación de B2.

La interfaz web y las pruebas finales de integración continúan
en desarrollo.

## Tecnologías utilizadas

| Tecnología | Función |
|---|---|
| Python 3.12 | Lenguaje de programación |
| Django 5.2 | Framework de desarrollo web |
| Django REST Framework | Servicios y API |
| PostgreSQL 16 | Base de datos relacional |
| Redis 7 | Intermediario de mensajes |
| Celery | Ejecución de tareas en segundo plano |
| Celery Beat | Programación de tareas periódicas |
| Docker | Contenedores de desarrollo |
| Docker Compose | Orquestación de servicios |
| Bootstrap | Diseño de interfaces web |
| Pytest | Pruebas automatizadas |
| GNU Make | Automatización de comandos |
| Git y GitHub | Control de versiones |

## 1. Requisitos previos

Para ejecutar el proyecto mediante Docker se necesita:

- Git.
- Docker Desktop en Windows o Docker Engine en Linux.
- Docker Compose.
- GNU Make (opcional).

No es necesario instalar PostgreSQL, Redis ni Python directamente
en el equipo si se utiliza Docker.

## 2. Descargar el proyecto

```powershell
git clone https://github.com/yendersonedwin-cloud/transporte-intermunicipal.git

cd transporte-intermunicipal

git switch develop
```

Durante el desarrollo, utilizar la rama que corresponda a la tarea.
La configuración de Docker debe estar disponible en la rama seleccionada.

## 3. Configurar las variables de entorno

Desde la carpeta que contiene manage.py y compose.yaml,
crear el archivo .env si todavía no existe:

```powershell
Copy-Item .env.example .env
```

Abrir el archivo .env y configurar las siguientes variables:

```dotenv
DEMO_ADMIN_PASSWORD=
DEMO_CLIENT_PASSWORD=
```

Asignar una contraseña diferente a cada cuenta de demostración.

No utilizar contraseñas personales ni publicar el archivo .env
en el repositorio.

El archivo .env.example es únicamente una plantilla de configuración.

## 4. Levantar el proyecto con Docker

Iniciar Docker Desktop y ejecutar:

```powershell
docker compose up -d --build
```

Consultar el estado de los servicios:

```powershell
docker compose ps
```

Deben estar funcionando los siguientes servicios:

| Servicio | Responsabilidad |
|---|---|
| web | Aplicación Django |
| db | Base de datos PostgreSQL |
| redis | Intermediario de mensajes |
| worker | Ejecución de tareas Celery |
| beat | Programación de tareas periódicas |

## 5. Aplicar las migraciones

```powershell
docker compose exec web python manage.py migrate
```

Este comando prepara la estructura de la base de datos.

## 6. Cargar datos de demostración

```powershell
docker compose exec web python manage.py seed_demo
```

El comando prepara los siguientes datos:

| Elemento | Valor |
|---|---|
| Origen | Pamplona |
| Destino | Cúcuta |
| Duración estimada | 2 horas |
| Bus | DEM001 |
| Capacidad | 20 sillas |
| Conductor | Conductor de demostración |
| Documento del conductor | 1000000003 |
| Precio por pasajero | $35.000 COP |
| Horario inicial | Día siguiente a las 8:00 a. m. |

La salida es programada mediante el servicio de despacho,
respetando las validaciones del sistema.

El comando reutiliza los registros existentes y evita crear
duplicados durante ejecuciones consecutivas.

Si existe un viaje futuro que coincide con los datos de
demostración, se reutiliza. Cuando deja de existir una salida
futura coincidente, se programa una nueva.

## 7. Acceder a la aplicación

Página principal:

http://localhost:8000/

Panel administrativo:

http://localhost:8000/admin/

Comprobación de disponibilidad:

http://localhost:8000/health/

### Cuentas de demostración

| Rol | Correo | Contraseña |
|---|---|---|
| Administrador | admin@viaandina.example | DEMO_ADMIN_PASSWORD |
| Cliente | cliente@viaandina.example | DEMO_CLIENT_PASSWORD |

Las contraseñas corresponden a los valores definidos en el
archivo .env de cada integrante.

Estas cuentas son exclusivas del entorno de desarrollo y demostración.

Si las cuentas ya existen, seed_demo conserva sus contraseñas
y no modifica sus permisos.

## 8. Automatización mediante Makefile

Si GNU Make está instalado, se pueden utilizar los siguientes comandos:

| Comando | Descripción |
|---|---|
| make up | Iniciar los servicios |
| make down | Detener y retirar los contenedores |
| make build | Reconstruir las imágenes e iniciar los servicios |
| make restart | Reiniciar los servicios |
| make ps | Consultar el estado de los servicios |
| make logs | Consultar registros en tiempo real |
| make migrate | Aplicar migraciones |
| make seed | Cargar datos de demostración |
| make test | Ejecutar las pruebas automatizadas |
| make shell | Abrir la consola de Django |
| make check | Verificar la configuración de Django |

### Instalación rápida mediante Make

```powershell
make build
make migrate
make seed
make check
```

Make es opcional. Todos estos procedimientos también pueden
realizarse directamente mediante Docker Compose.

## 9. Pruebas automatizadas

Ejecutar todas las pruebas:

```powershell
make test
```

Alternativamente:

```powershell
docker compose exec web python -m pytest -v
```

El entorno de pruebas utiliza config.settings.test mediante
la configuración de pyproject.toml.

Por defecto se utiliza SQLite en memoria.
Las pruebas específicas de PostgreSQL pueden configurarse
mediante TEST_DATABASE_URL.

### Última validación de B2

- 39 pruebas superadas.
- Configuración de Django sin errores.
- Datos de demostración verificados.
- Viaje visible desde el buscador.
- 20 sillas disponibles en el viaje.
- Autenticación con ambos roles verificada.
- Ejecuciones consecutivas de seed_demo sin duplicados.

La cobertura de servicios y las pruebas finales de concurrencia
se verificarán en la etapa de integración y entrega.

## 10. Automatización de reservas

La liberación de reservas vencidas utiliza tres componentes:

- Redis como intermediario de mensajes.
- Celery Worker para ejecutar las tareas.
- Celery Beat para programar su ejecución periódica.

Las reservas tienen una duración de 10 minutos.

Celery Beat está configurado para ejecutar la tarea de
expiración cada 30 segundos en el entorno Docker.

Para consultar los registros:

```powershell
docker compose logs -f worker beat
```

## 11. Persistencia de datos

PostgreSQL utiliza un volumen administrado por Docker para
conservar la información de la aplicación.

Para detener el entorno:

```powershell
docker compose down
```

Este comando conserva los volúmenes.

No utilizar docker compose down -v a menos que se quiera
eliminar intencionalmente la base de datos del entorno.

Si se modifica COMPOSE_PROJECT_NAME, Docker puede utilizar
un conjunto diferente de contenedores y volúmenes.

## 12. Desarrollo sin Docker

Para quienes prefieran trabajar con Python directamente,
se conserva la alternativa de desarrollo local.

Crear un entorno virtual:

```powershell
py -3.12 -m venv .venv
```

Activarlo:

```powershell
.\.venv\Scripts\Activate.ps1
```

Instalar dependencias:

```powershell
python -m pip install -r requirements-dev.txt
```

Configurar .env con los datos de PostgreSQL y Redis locales.

Aplicar migraciones:

```powershell
python manage.py migrate
```

Iniciar Django:

```powershell
python manage.py runserver
```

Ejecutar las pruebas:

```powershell
python -m pytest -v
```

Esta modalidad requiere configurar PostgreSQL y, para utilizar
la automatización, disponer de Redis, Celery Worker y Celery Beat.

Docker Compose es la modalidad recomendada para la demostración
y las pruebas de integración del equipo.

## 13. Alcance y reglas del servicio

- Consulta pública de viajes por origen, destino y fecha.
- Solo el cliente autenticado puede comprar tiquetes.
- Únicamente el titular puede cancelar sus tiquetes.
- Cada compra reúne entre uno y cinco pasajeros del mismo viaje.
- Se registra nombre, documento y silla de cada pasajero.
- Una silla admite una sola ocupación vigente por viaje.
- La reserva vence a los diez minutos.
- Se emite un tiquete por pasajero tras confirmar un pago
  con reserva vigente.
- La pasarela de pago simulada admite tarjeta y PSE.
- Un pago rechazado libera las sillas.
- El administrador programa un bus y un conductor por viaje.
- Los horarios de un mismo bus o conductor no pueden cruzarse.

### Política de reembolsos

| Anticipación de la cancelación | Reembolso |
|---|---|
| Más de 24 horas | 90 % |
| Entre 2 y 24 horas inclusive | 50 % |
| Menos de 2 horas, antes de la salida | 0 % |

## 14. Arquitectura y entregas

| Fase | Módulo o entrega | Resultado previsto |
|---|---|---|
| 1 | config/ y apps/core/ | Base Django |
| 2 | accounts | Registro y autenticación |
| 3 | routes | Despachos y consulta de viajes |
| 4 | bookings | Pasajeros y reservas temporales |
| 5 | payments | Pagos, tiquetes y reembolsos |
| 6 | Celery y Redis | Expiración automática |
| 7 | Django y Bootstrap | Interfaz web |
| 8 | Pruebas de integración | Validación del sistema |
| 9 | Docker y documentación | Instalación reproducible |

## 15. Organización del proyecto

```text
apps/
    accounts/
    bookings/
    core/
    payments/
    routes/

config/
    settings/

docs/

manage.py
Dockerfile
compose.yaml
Makefile
.env.example
requirements.txt
requirements-dev.txt
pyproject.toml
README.md
```

config/settings separa los ajustes comunes, de desarrollo,
de producción y de pruebas.

apps/core contiene los componentes compartidos.

Cada módulo organiza sus modelos, servicios, validaciones
y pruebas según las necesidades del dominio.

## 16. Flujo de trabajo con Git

El proyecto utiliza las siguientes ramas:

- main: versión de entrega.
- develop: integración del equipo.
- feature/*: implementación de funcionalidades.

Cada integrante trabaja en su propia rama y presenta sus
cambios mediante un Pull Request hacia develop.

Los cambios deben revisarse y probarse antes de integrarse.

## 17. Convenciones de desarrollo

- Identificadores de código en inglés.
- Textos visibles y docstrings en español.
- Documentación de las reglas de negocio.
- Uso de Args, Returns y Raises cuando corresponda.
- Ruff para análisis de código.
- Black para formato.
- isort para organización de importaciones.
- Pytest para pruebas automatizadas.
- Pre-commit para controles previos a los commits.

Para instalar los hooks en el entorno local:

```powershell
pre-commit install
```

## 18. Entornos

| Entorno | Configuración |
|---|---|
| Desarrollo | config.settings.dev |
| Pruebas | config.settings.test |
| Producción | config.settings.prod |

El entorno de producción requiere configurar SECRET_KEY,
ALLOWED_HOSTS, DATABASE_URL y DEFAULT_FROM_EMAIL.

La configuración Docker incluida está orientada al desarrollo
y a la demostración académica, no al despliegue en producción.

## 19. Solución de problemas frecuentes

### Docker no está disponible

Comprobar que Docker Desktop esté iniciado.

### No configuration file provided

Verificar que la terminal esté ubicada en la carpeta
que contiene compose.yaml.

### Los cambios en Python no aparecen

Reconstruir la imagen:

```powershell
docker compose up -d --build
```

### No se reconoce el comando make

Instalar GNU Make o utilizar directamente Docker Compose.

### No aparece el viaje de demostración

Ejecutar nuevamente:

```powershell
make seed
```

Comprobar la fecha de salida indicada por el comando.

### No existe un administrador de demostración

Verificar que las variables DEMO_ADMIN_PASSWORD y
DEMO_CLIENT_PASSWORD estén configuradas en .env.

Recrear el servicio web:

```powershell
docker compose up -d web
```

Después ejecutar nuevamente seed_demo.

## 20. Equipo y participación

Proyecto académico desarrollado por cinco integrantes
del programa de Ingeniería de Sistemas.

Las responsabilidades incluyen desarrollo, integración,
diseño web, automatización, pruebas y documentación.

- [Guía de contribución](CONTRIBUTING.md)
- [Registro de aportes](docs/contributions.md)
### Verificar el correo al registrarse

En **Registrarme**, ingresa tu correo y abre el enlace recibido. Tendrás 30 minutos para completar el formulario y elegir tu contraseña. La cuenta se crea al enviar ese formulario. Las cuentas existentes siguen usando su acceso habitual.

Por defecto el correo de desarrollo aparece en `docker compose logs web`. Para recibirlo en un buzón real, configura en tu archivo local `.env` los datos del servicio SMTP que usarás:

```dotenv
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.tu-proveedor.example
EMAIL_PORT=587
EMAIL_USE_TLS=true
EMAIL_HOST_USER=usuario-del-servicio
EMAIL_HOST_PASSWORD=credencial-del-servicio
DEFAULT_FROM_EMAIL=remitente-autorizado@tu-dominio.example
```

Usa un proveedor con STARTTLS, el remitente autorizado y su credencial de aplicación. Mantén esa credencial en tu equipo. Ejecuta `docker compose up -d --build web` y luego `docker compose exec web python manage.py migrate`. El enlace usa la dirección con la que abriste el sitio: en una demo local, ábrelo en el mismo computador. Para otros equipos se necesita una dirección del sitio accesible desde ellos.
