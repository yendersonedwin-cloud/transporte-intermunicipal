# Fase 2 · Cuentas y acceso

## Probar en Windows

Desde la carpeta de manage.py y usando el entorno creado en la carpeta superior:

```powershell
$python = "..\.venv\Scripts\python.exe"
& $python -m pip install -r requirements-dev.txt
& $python manage.py check --settings=config.settings.test
& $python -m pytest -q
```

Si creaste el entorno dentro del proyecto, usa `$python = ".\.venv\Scripts\python.exe"`. Para trabajar entre dos personas, quien desarrolle el backend puede revisar models.py, services.py y la migración; quien integre la web puede recorrer forms.py, urls.py y templates/accounts. Cada persona acredita los cambios y comprobaciones que efectivamente realice.

## Abrir el sitio con PostgreSQL

Usa una base de desarrollo nueva para el usuario personalizado de esta fase. Si ya tienes una base con migraciones del usuario antiguo, conserva esa base y utiliza una nueva para esta instalación. Copia .env.example a .env si aún no existe y configura DATABASE_URL con el nombre de tu base y tus credenciales locales.

```powershell
& $python manage.py migrate
& $python manage.py runserver
```

Abre http://127.0.0.1:8000/accounts/register/. Registra una cuenta con datos ficticios, ingresa con su correo, abre Mi cuenta y cierra sesión. En el ingreso, selecciona «Olvidé mi contraseña» y solicita un enlace. El correo de desarrollo aparece en la terminal del servidor. El enlace vence en una hora y cambiar la contraseña invalida el enlace utilizado. Django firma el token usando el estado del usuario, sin guardar el enlace ni el token como campos de la cuenta.

Para el panel ejecuta `manage.py createsuperuser` con el mismo Python y visita /admin/. El registro público siempre crea un cliente. El rol administrativo se representa con is_staff y los permisos de Django.

## API y límites

POST /api/v1/auth/token/ recibe email y password y devuelve access y refresh. POST /api/v1/auth/token/refresh/ recibe refresh. La web usa sesiones y solicitudes POST protegidas con CSRF. El ingreso y la emisión de tokens comparten un máximo de diez envíos por dirección en diez minutos; la solicitud de recuperación admite cinco. En producción configura REDIS_URL para compartir estos contadores entre procesos. Detrás de un proxy se utiliza la dirección de conexión que entrega el servidor en REMOTE_ADDR.

## Equivalencia del modelo

| Diagrama | Django |
|---|---|
| Usuario, idUsuario | User, id |
| nombre, correo, telefono | name, email, phone |
| tipoDocumento, documento | document_type, document |
| rol | is_staff y permisos de Django |
| contrasenaHash | password (hash gestionado por Django) |
| tokenHash, venceToken | Token firmado y PASSWORD_RESET_TIMEOUT |
