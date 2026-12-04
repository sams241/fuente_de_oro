# Backend Fuente de Oro (FastAPI + MySQL)

API REST del sistema de inventarios. Estado actual: configuración por entorno, conexión a MySQL,
health checks, errores uniformes, CORS, usuario administrador y login con JWT, CRUD de productos, proveedores y tiendas, **compras, traslados, pedidos y entregas** (mueven inventario), **existencias, historial y reporte de ventas**, y pruebas.

## Requisitos
- Python 3.11 o superior (probado con 3.12).
- MySQL 8.0.16 o superior con las migraciones `000` a `007` aplicadas (carpeta `database/`). **Si ya tenías la base, aplica la 007** (ver `database/README.md`); sin ella `/health/db` responde `db_outdated`.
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
- `GET /health` y `GET /health/db` (esperado: `"ultima_migracion":"007"`).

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

## Productos (`/api/v1/productos`)
Todas las rutas exigen sesión iniciada.

| Ruta | Descripción |
|---|---|
| `GET /api/v1/productos` | Lista. Filtros: `activo` (true/false), `q` (texto en el nombre), `limit` (1-200, por defecto 50), `offset`. Responde `{items, total, limit, offset}`. |
| `POST /api/v1/productos` | Crea (201). Cuerpo: `nombre` y `descripcion` opcional. Queda activo. |
| `GET /api/v1/productos/{id}` | Consulta uno (también si está inactivo). |
| `PATCH /api/v1/productos/{id}` | Actualización parcial: `nombre`, `descripcion` (null la borra) y `activo`. Desactivar = `{"activo": false}`. |

Reglas: nombre de 1 a 50 caracteres, único sin importar mayúsculas ni tildes; descripción hasta 255
(vacía se guarda como nula); campos desconocidos se rechazan (422). **No existe DELETE**: los productos tienen
historial, así que se desactivan. Errores: `product_not_found` (404), `duplicate_name` (409), `validation_error` (422).

## Proveedores y tiendas (`/api/v1/proveedores`, `/api/v1/tiendas`)
Mismas 4 rutas y mismas reglas que productos (listar con `activo`, `q`, `limit`, `offset`; crear; consultar; `PATCH`
para actualizar o desactivar), todas con sesión iniciada y **sin DELETE**. Diferencias con productos:
- El nombre **no es único**: puede haber dos proveedores o dos tiendas con el mismo nombre (no hay error 409).
- Nombre de 1 a 120 caracteres; `direccion` hasta 255; las tiendas tienen además `contacto` (hasta 120).
- `telefono` (hasta 30): solo números, espacios y `+ ( ) - .`, con entre 7 y 15 dígitos. Vacío se guarda como nulo.
- En `PATCH`, `null` borra `telefono`, `direccion` y `contacto`; `nombre` y `activo` no pueden ser nulos.
- Errores: `supplier_not_found` / `store_not_found` (404) y `validation_error` (422).
- Al llamar a la API con `curl`, codifica los acentos en la URL (`curl -G --data-urlencode "q=Plátano" ...`);
  los navegadores y `fetch` lo hacen solos.

## Compras (`/api/v1/compras`)
Todas las rutas exigen sesión iniciada. **Registrar una compra** crea la compra, sus líneas y una
`ENTRADA_COMPRA` por línea en la Bodega, **en una sola transacción**: o queda todo o no queda nada.

| Ruta | Descripción |
|---|---|
| `POST /api/v1/compras` | Registra una compra (201) y devuelve el documento con sus líneas, subtotales y totales. |
| `GET /api/v1/compras` | Lista (más recientes primero) con `proveedor_id`, `desde`, `hasta` (AAAA-MM-DD, inclusive), `limit`, `offset`. Cada fila trae líneas, bolsas y valor total. |
| `GET /api/v1/compras/{id}` | Consulta una compra con todas sus líneas. |

Cuerpo de `POST`: `proveedor_id`, `lineas` (obligatorios) y, opcionales, `fecha`, `referencia` (hasta 60, p. ej. número
de factura) y `observaciones` (hasta 500). Cada línea: `producto_id`, `cantidad_bolsas` y `precio_compra_unitario`.
```json
{"proveedor_id": 1, "referencia": "FAC-001",
 "lineas": [{"producto_id": 3, "cantidad_bolsas": 100, "precio_compra_unitario": 18000},
            {"producto_id": 4, "cantidad_bolsas": 60,  "precio_compra_unitario": 24000.50}]}
```

Reglas:
- Proveedor y productos deben **existir y estar activos**; si no, 422 (`invalid_supplier`, o `invalid_products` con el detalle
  por línea) y no se guarda nada.
- De 1 a 50 líneas, sin productos repetidos. Cantidad: entero de 1 a 1.000.000. Precio por bolsa: mayor que 0, máximo 2 decimales
  (se acepta como número o como texto). El precio queda en la línea de **esa** compra, no en el producto.
- `fecha` es la fecha de negocio (hora de Colombia, UTC-5); si se omite es hoy y **no puede ser futura**. Una compra de otro día
  registra su movimiento a las 12:00 de Colombia de esa fecha, para que el historial la ubique en el día correcto.
- Dinero: sale como número en pesos (p. ej. `19000.5`); las horas (`creado_en`) salen en UTC con `Z`.
- **No hay PATCH ni DELETE**: una compra ya movió inventario. Un error de digitación se corregirá con una anulación (pendiente).
- Requiere que existan las ubicaciones del seed; si falta `Bodega` responde 500 `location_missing` y no guarda nada.
- Errores: `invalid_supplier`, `invalid_products`, `invalid_range` (desde > hasta), `validation_error` (422), `purchase_not_found` (404).

Comprobar el inventario después de comprar: `GET /api/v1/inventario/existencias` o, en SQL:
```sql
SELECT * FROM v_existencias WHERE ubicacion = 'Bodega';
```
Limitación conocida: nada impide registrar dos veces la misma compra si se envía dos veces. Se resolverá con una clave de
idempotencia (migración futura).

## Traslados (`/api/v1/traslados`) y ubicaciones (`/api/v1/ubicaciones`)
Todas las rutas exigen sesión iniciada. Un traslado mueve mercancía entre ubicaciones (normalmente **Bodega -> Camión**,
al cargar el camión). **El total no cambia, solo la ubicación**: por cada línea se crean dos movimientos
(`TRASLADO_SALIDA` en el origen y `TRASLADO_ENTRADA` en el destino) junto con el traslado y sus líneas, **en una sola transacción**.

| Ruta | Descripción |
|---|---|
| `POST /api/v1/traslados` | Registra un traslado (201). |
| `GET /api/v1/traslados` | Lista (más recientes primero) con `desde`, `hasta` (inclusive), `limit`, `offset`. |
| `GET /api/v1/traslados/{id}` | Consulta un traslado con sus líneas. |
| `GET /api/v1/ubicaciones` | Lista las ubicaciones (Bodega, Camión) con su id. |

Cuerpo de `POST`: `lineas` (obligatorio; cada una con `producto_id` y `cantidad_bolsas`) y, opcionales, `fecha`, `observaciones`,
`ubicacion_origen_id`, `ubicacion_destino_id` (por defecto Bodega -> Camión) y `confirmar_saldo_negativo` (por defecto `false`).
```json
{"observaciones": "Carga de la mañana",
 "lineas": [{"producto_id": 3, "cantidad_bolsas": 20}, {"producto_id": 4, "cantidad_bolsas": 5}]}
```

**Regla de saldo negativo.** Si alguna línea deja saldo negativo en el origen, la API responde **409 `insufficient_stock`** con el
detalle por línea (`disponible`, `solicitado`, `saldo_resultante`) y **no guarda nada** (ni las líneas que sí alcanzaban).
Si el administrador confirma que es correcto, se reenvía la misma solicitud con `"confirmar_saldo_negativo": true`: se registra y la
respuesta trae `advertencias`. Los saldos negativos que queden se listan con `SELECT * FROM v_saldos_negativos;`.

Otras reglas:
- Origen y destino deben existir (`invalid_location`, 422) y ser distintos (422). Se puede devolver mercancía Camión -> Bodega
  indicando los ids de las ubicaciones; se valida contra el saldo del **origen** que se indique.
- Los productos deben existir y estar activos (`invalid_products`, con el detalle por línea), sin repetidos. Cantidad entera de 1 a 1.000.000.
- `fecha`: igual que en compras (hora de Colombia, no futura; si no es hoy, los movimientos caen a las 12:00 de Colombia).
- **No hay PATCH ni DELETE**. Otros errores: `invalid_range`, `validation_error` (422), `transfer_not_found` (404), `location_missing` (500).

## Pedidos (`/api/v1/pedidos`)
Todas las rutas exigen sesión iniciada. Un pedido es la solicitud comercial de una tienda: **crearlo no mueve inventario**
(eso lo hacen las entregas).

| Ruta | Descripción |
|---|---|
| `POST /api/v1/pedidos` | Crea un pedido (201) con sus líneas. |
| `GET /api/v1/pedidos` | Lista (más recientes primero) con `estado`, `tienda_id`, `desde`, `hasta`, `limit`, `offset`. Cada fila trae bolsas solicitadas, entregadas y pendientes. |
| `GET /api/v1/pedidos/{id}` | Detalle: por línea lo solicitado, lo entregado, lo **pendiente** (negativo = se entregó de más), el valor acordado y el valor realmente vendido, más la lista de entregas. |
| `POST /api/v1/pedidos/{id}/cancelar` | ABIERTO -> CANCELADO, **solo si no tiene entregas**. |
| `POST /api/v1/pedidos/{id}/cerrar` | ABIERTO -> CERRADO: el administrador lo da por cumplido (no se cierra solo). |
| `POST /api/v1/pedidos/{id}/reabrir` | CERRADO -> ABIERTO (por si se cerró por error). Un pedido cancelado no se reabre. |

Cuerpo de `POST`: `tienda_id`, `lineas` y, opcionales, `fecha` y `observaciones`. Cada línea: `producto_id`, `cantidad_bolsas` y
`precio_acordado` (obligatorio, mayor que 0, máximo 2 decimales).
```json
{"tienda_id": 2, "lineas": [{"producto_id": 3, "cantidad_bolsas": 20, "precio_acordado": 21000}]}
```
Reglas: tienda y productos deben existir y estar **activos** (`invalid_store`, `invalid_products`); sin productos repetidos; fecha no
futura. **No se editan las líneas** (no hay PATCH ni DELETE): si hay un error y el pedido no tiene entregas, se cancela y se crea de
nuevo; para entregar un producto que no estaba en el pedido, se crea otro pedido. Errores de estado: `order_not_open`,
`order_has_deliveries`, `order_not_closed` (409) y `order_not_found` (404).

## Entregas (`/api/v1/entregas`)
Todas las rutas exigen sesión iniciada. **Registrar una entrega** crea la entrega, sus líneas y una `SALIDA_ENTREGA` por línea en el
**Camión**, en una sola transacción. No hay PATCH ni DELETE.

| Ruta | Descripción |
|---|---|
| `POST /api/v1/entregas` | Registra una entrega (201). |
| `GET /api/v1/entregas` | Lista con `pedido_id`, `tienda_id`, `desde`, `hasta`, `limit`, `offset`. |
| `GET /api/v1/entregas/{id}` | Consulta una entrega con sus líneas y **lo que falta del pedido**. |

Cuerpo de `POST`: `pedido_id`, `lineas` y, opcionales, `fecha`, `recibido_por`, `observaciones` y `confirmar_saldo_negativo`. Cada línea:
`producto_id` (debe ser un producto **del pedido**), `cantidad_bolsas` y, opcional, `precio_venta_unitario` (el precio **real**; si se omite se
usa el acordado en el pedido).
```json
{"pedido_id": 2, "recibido_por": "Marta",
 "lineas": [{"producto_id": 3, "cantidad_bolsas": 8}, {"producto_id": 4, "cantidad_bolsas": 5, "precio_venta_unitario": 25000}]}
```
Reglas:
- Solo sobre pedidos **ABIERTOS** (`order_not_open`, 409). Se puede entregar **más o menos** de lo pedido (sin tope). Un producto desactivado
  después del pedido se puede seguir entregando.
- **Saldo negativo en el camión**: si la entrega lo deja negativo, responde **409 `insufficient_stock`** con el detalle por línea y **no guarda
  nada**. Si el administrador confirma, se reenvía con `"confirmar_saldo_negativo": true` y se registra (la respuesta trae `advertencias`).
  Lo que hay en la Bodega no cuenta: primero hay que trasladarlo al camión.
- La respuesta incluye el estado del pedido **después** de la entrega (`pedido.detalles`: entregado y pendiente por línea).
- Errores: `invalid_order`, `invalid_products` (producto que no está en el pedido), `insufficient_stock`, `order_not_open`, `invalid_range`,
  `validation_error`, `delivery_not_found` (404), `location_missing` (500).

**Idempotencia (doble toque o mala señal en el celular).** Envía la cabecera `Idempotency-Key` con un identificador único **por intento de
entrega** (8 a 64 caracteres: letras, números, guion o guion bajo). Si la misma petición llega más de una vez, **no se duplica**: la primera
responde 201 y las repetidas responden **200** con la cabecera `Idempotent-Replayed: true` y la misma entrega. La misma clave en un pedido
distinto da `idempotency_key_reused` (409). Si la entrega falla, la clave **no se gasta** y se puede reintentar con ella. Sin la cabecera no
hay protección. En el frontend:
```js
const llave = crypto.randomUUID();   // al abrir/confirmar la pantalla; reutilízala en los reintentos y renuévala tras un éxito
const r = await fetch("/api/v1/entregas", {
  method: "POST",
  headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json", "Idempotency-Key": llave },
  body: JSON.stringify(entrega),
});
// 409 insufficient_stock -> mostrar details, y si confirma: reenviar con confirmar_saldo_negativo: true y la MISMA llave
```

## Existencias, historial y reporte de ventas
Solo lectura; todas las rutas exigen sesión iniciada.

| Ruta | Descripción |
|---|---|
| `GET /api/v1/inventario/existencias` | Saldo por producto y ubicación (Bodega, Camión), con total por producto, totales por ubicación y total general. Muestra los productos activos y los inactivos que aún tengan saldo. |
| `GET /api/v1/inventario/saldos-negativos` | Saldos negativos por corregir (los que se confirmaron con advertencia). |
| `GET /api/v1/inventario/movimientos` | Historial, más reciente primero. Filtros: `producto_id`, `ubicacion_id`, `tipo`, `desde`, `hasta` (días de Colombia, inclusive), `limit`, `offset`. Cada movimiento indica su documento de origen (`compra`, `entrega` o `traslado` con su id). Con `producto_id` **y** `ubicacion_id` devuelve también `saldo_actual`. |
| `GET /api/v1/reportes/ventas` | Ventas = lo **entregado** por el **precio real** de cada entrega (no lo pedido). Parámetros: `desde`, `hasta` (por defecto, lo que va del mes), `agrupar_por` (`dia`, `mes`, `producto` o `tienda`), `tienda_id`, `producto_id`. Devuelve totales (entregas, bolsas, valor) y filas con bolsas, valor y precio promedio. |

El día se corta a la medianoche de Colombia (05:00 UTC), no a la de UTC. Los pedidos pendientes se consultan con
`GET /api/v1/pedidos?estado=ABIERTO`.

## Cómo crear un módulo nuevo
Copia el patrón de productos, en este orden:
1. `app/models.py`: añade el modelo ORM (solo describe la tabla; el esquema lo crean las migraciones).
2. `app/schemas/<modulo>.py`: `Crear`, `Actualizar` (todos los campos opcionales) y `Out`.
3. `app/services/<modulo>.py`: reglas de negocio; lanza `AppError` y hace un único `commit` al final.
4. `app/routers/<modulo>.py`: rutas finas, con `dependencies=[Depends(get_current_user)]` en el `APIRouter`.
5. `app/main.py`: `app.include_router(...)`.
6. `tests/test_<modulo>.py`: usa las fixtures `auth_client` y `admin_headers`.

## Pruebas
```bash
python -m pytest -v
```
Las pruebas de autenticación, de los CRUD y de todo el negocio usan SQLite en memoria y **no tocan tu MySQL**. La prueba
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
  routers/           # health.py, auth.py, productos.py, proveedores.py, tiendas.py, compras.py, traslados.py, ubicaciones.py,
                     #   pedidos.py, entregas.py, inventario.py, reportes.py (rutas finas)
  schemas/           # modelos de entrada/salida (comunes.py: Pagina, teléfono, base de PATCH)
  services/          # lógica de negocio (productos, proveedores, tiendas, compras, traslados,
                     #   pedidos, entregas, reportes)
                     #   inventario.py: saldos | validaciones.py: productos activos (compartidos)
  tiempo.py          # hora de Colombia (UTC-5) y fechas de movimientos
scripts/crear_admin.py
tests/
```

## Convenciones para los siguientes módulos
- Reglas de negocio: lanzar `AppError(status, code, mensaje)` desde los servicios.
- Cada operación de negocio hace un único `db.commit()` al final; si algo falla antes, no se guarda nada.
- Rutas de negocio bajo `/api/v1/...` y protegidas con `Depends(get_current_user)`; `/health` queda en la raíz.
- Fechas de negocio las decide el backend en hora de Colombia (`app/tiempo.py`); la base guarda las horas en UTC.
- Las operaciones que mueven inventario (compras, traslados, entregas) reutilizan `services/validaciones.py` e
  `services/inventario.py` y crean documento, líneas y movimientos en una
  sola transacción, con `flush()` para obtener ids y un único `commit()`; ante cualquier error, `rollback()`.
