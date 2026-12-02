# Transporte intermunicipal · Fase 1

Requiere Python 3.12. Desde esta carpeta en PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python manage.py check --settings=config.settings.test
.\.venv\Scripts\python manage.py test apps.core --settings=config.settings.test
```

En Linux, usa python3.12 y .venv/bin/python. Para desarrollo, copia .env.example a .env y ajusta DATABASE_URL a tu PostgreSQL local. Usa manage.py runserver para abrir /health/. Esta ruta comprueba el proceso web. Las migraciones iniciales del usuario personalizado se aplicarán en la fase 2, antes de utilizar el panel administrativo.

## Organización

config/settings separa los ajustes comunes, desarrollo, producción y pruebas. apps/core contiene la base abstracta de auditoría y la paginación de la API. Cada dominio incorporará sus servicios de escritura y selectores de lectura al implementarse. Los permisos por rol y titularidad se incorporan junto con los modelos correspondientes.

## Convenciones

Los identificadores están en inglés. Los textos visibles y las docstrings están en español. En cada servicio se documentan las condiciones del negocio y, cuando corresponda, Args, Returns y Raises. Ruff revisa las docstrings, isort ordena importaciones y Black aplica el formato. Para usar los hooks activa el entorno y ejecuta pre-commit install dentro del repositorio Git.

## Entornos

Desarrollo usa config.settings.dev, correo en consola y PostgreSQL. Las pruebas usan config.settings.test y SQLite en memoria por defecto. TEST_DATABASE_URL permite probar con PostgreSQL. La producción usa config.settings.prod y requiere SECRET_KEY, ALLOWED_HOSTS, DATABASE_URL y DEFAULT_FROM_EMAIL. RESERVATION_TTL_MINUTES define el plazo de reserva en minutos y toma 10 por defecto.
