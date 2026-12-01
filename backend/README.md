# Backend Fuente de Oro (FastAPI + MySQL)

API REST del sistema de inventarios. Estado actual: esqueleto con configuración por variables de
entorno, conexión a MySQL, health checks, manejo uniforme de errores, CORS y pruebas.

## Requisitos
- Python 3.11 o superior (probado con 3.12).
- MySQL 8.0.16 o superior con las migraciones `000` a `006` ya aplicadas (ver la carpeta de base de datos).
- Un usuario de MySQL para la aplicación (bloque comentado en `migraciones/000_crear_base.sql`).

## Instalación (ejecutar dentro de `backend/`)
```bash
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows (PowerShell):
#   .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

cp .env.example .env        # Windows: copy .env.example .env
# Edita .env con la clave real del usuario fuente_app. Nunca subas .env a Git.
```

## Ejecutar
```bash
uvicorn app.main:app --reload
```
- Documentación interactiva: http://127.0.0.1:8000/docs (se desactiva con `APP_ENV=production`).
- `GET /health` → la API responde.
- `GET /health/db` → MySQL responde y devuelve la última migración aplicada (esperado: `"006"`).

## Pruebas
```bash
python -m pytest -v
```
Esperado: 6 pruebas pasan. Si MySQL no está disponible, la prueba `test_health_db_con_mysql_real` se omite.

## Estructura
```
app/
  main.py          # crea la app: CORS, errores, routers
  config.py        # variables de entorno (Settings)
  database.py      # engine de MySQL y sesión por petición (get_db)
  errors.py        # AppError y manejadores: formato único de error
  routers/health.py
tests/
```

## Convenciones para los siguientes módulos
- Formato de error: `{"error": {"code": "...", "message": "...", "details": [...]}}`.
- Reglas de negocio: lanzar `AppError(status, code, mensaje)` desde los servicios.
- Cada operación de negocio hace un único `db.commit()` al final; si algo falla antes, no se guarda nada.
- Rutas de negocio bajo `/api/v1/...`; `/health` queda en la raíz.
- Fechas de negocio las decide el backend en hora de Colombia; la base guarda las horas en UTC.
