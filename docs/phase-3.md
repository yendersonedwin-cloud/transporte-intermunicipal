# Fase 3 · Rutas y despachos

Con la terminal de PowerShell en la carpeta de manage.py y el entorno de desarrollo en la carpeta superior:

```powershell
$python = "..\.venv\Scripts\python.exe"
& $python -m pip install -r requirements-dev.txt
& $python -m pytest -q
& $python manage.py migrate
```

Para ingresar al panel propio usa una cuenta administrativa. Si necesitas crear la primera, ejecuta `& $python manage.py createsuperuser` y completa los datos. Arranca Django con `& $python manage.py runserver`.

## Demostración

1. Abre http://127.0.0.1:8000/dispatch/ e inicia sesión como administrador.
2. Agrega la ruta Pamplona → Cúcuta, con duración estimada de 120 minutos.
3. Registra un bus de 20 sillas y un conductor con datos ficticios. Deja los recursos activos.
4. Agrega un viaje para una fecha futura. Introduce salida y llegada como AAAA-MM-DD HH:MM:SS, por ejemplo a las 08:00:00 y 10:00:00 del mismo día. Selecciona la ruta, el bus y el conductor e indica 35000 como precio.
5. Abre http://127.0.0.1:8000/ y busca el viaje por origen, destino y fecha. Los horarios se interpretan en America/Bogota.
6. Intenta programar otra salida el mismo día a las 09:00 con ese bus o conductor. El panel debe rechazarla. A las 10:00 los recursos vuelven a estar disponibles.

## Archivos para revisar

models.py define Route, Bus, Driver y Trip. services.py bloquea los recursos y guarda el despacho en una transacción. validators.py comprueba los cruces. selectors.py comparte los filtros entre la web y GET /api/v1/trips/. El panel propio vive en /dispatch/ y el panel Django en /admin/. La búsqueda pública muestra la capacidad del vehículo; la ocupación por silla se incorporará con las reservas en la fase 4.
