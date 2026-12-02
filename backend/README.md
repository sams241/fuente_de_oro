# Backend Fuente de Oro (FastAPI + MySQL)

API REST del sistema de inventarios. Estado actual: configuración por entorno, conexión a MySQL,
health checks, errores uniformes, CORS, **usuario administrador y login con JWT**, y pruebas.

## Requisitos
- Python 3.11 o superior (probado con 3.12).
- MySQL 8.0.16 o superior con las migraciones `000` a `006` aplicadas (carpeta `database/`).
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
```

Edita `.env`: la clave de `fuente_app` y, **obligatorio**, un `JWT_SECRET` propio. Genéralo así y pégalo en `.env`:
```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```
La API no arranca si `JWT_SECRET` falta, tiene menos de 32 caracteres o sigue con el valor de ejemplo.
Nunca subas `.env` a Git.

## Crear el usuario administrador
```bash
python -m scripts.crear_admin
```
Pide la contraseña dos veces (no se muestra al escribir; mínimo 10 caracteres, sin contener el nombre de usuario).
Se guarda solo el hash argon2id. Si la olvidas:
```bash
python -m scripts.crear_admin --restablecer
```
Restablecer invalida todas las sesiones abiertas. (Si usas una consola que muestra lo que escribes, como la de
algunos editores, ejecútalo desde la terminal normal.)

## Ejecutar
```bash
uvicorn app.main:app --reload
```
- Documentación: http://127.0.0.1:8000/docs (se desactiva con `APP_ENV=production`).
  Para probar rutas protegidas, pulsa **Authorize** e ingresa usuario y contraseña.
- `GET /health` y `GET /health/db` (esperado: `"ultima_migracion":"006"`).

## Autenticación
| Ruta | Descripción |
|---|---|
| `POST /api/v1/auth/login` | Cuerpo `application/x-www-form-urlencoded` con `username` y `password`. Devuelve `access_token`, `token_type` y `expires_in` (segundos). |
| `GET /api/v1/auth/me` | Requiere `Authorization: Bearer <token>`. Devuelve el usuario de la sesión. |

Códigos de error (en el formato uniforme `{"error": {"code", "message"}}`):
`invalid_credentials` (401), `not_authenticated` (401), `invalid_token` (401), `token_expired` (401),
`too_many_attempts` (429, con cabecera `Retry-After`).

Reglas de seguridad implementadas:
- Mensaje idéntico para usuario inexistente, inactivo o clave errónea.
- Bloqueo tras `LOGIN_MAX_FAILURES` fallos (5 por defecto) durante `LOGIN_LOCK_MINUTES` (15). Es en memoria:
  se reinicia al reiniciar la API y la clave es IP + usuario. Ver notas en `app/rate_limit.py`.
- El token vence a los `ACCESS_TOKEN_EXPIRE_MINUTES` (720 = 12 h por defecto).
- Un token deja de servir si el usuario se desactiva o si cambia su contraseña.

**Proteger una ruta nueva:**
```python
from fastapi import Depends
from app.dependencies import get_current_user

@router.get("/algo")
def algo(usuario = Depends(get_current_user)):
    ...
```

## Pruebas
```bash
python -m pytest -v
```
Las pruebas de autenticación usan SQLite en memoria y **no tocan tu MySQL**. La prueba
`test_health_db_con_mysql_real` usa tu MySQL (lo único que lee) y se omite si no está disponible.

## Estructura
```
app/
  main.py            # crea la app: CORS, errores, routers, limitador de login
  config.py          # variables de entorno (Settings)
  database.py        # engine de MySQL y sesión por petición (get_db)
  models.py          # modelos ORM (describen tablas; el esquema lo crean las migraciones)
  security.py        # hash argon2id y tokens JWT
  rate_limit.py      # bloqueo de intentos fallidos
  dependencies.py    # get_current_user (protege rutas)
  errors.py          # AppError y formato único de error
  routers/           # health.py, auth.py
  schemas/           # modelos de entrada/salida de la API
scripts/crear_admin.py
tests/
```

## Convenciones para los siguientes módulos
- Reglas de negocio: lanzar `AppError(status, code, mensaje)` desde los servicios.
- Cada operación de negocio hace un único `db.commit()` al final; si algo falla antes, no se guarda nada.
- Rutas de negocio bajo `/api/v1/...` y protegidas con `Depends(get_current_user)`; `/health` queda en la raíz.
- Fechas de negocio las decide el backend en hora de Colombia; la base guarda las horas en UTC.
