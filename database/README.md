# Base de datos Fuente de Oro (MySQL 8.0.16 o superior)

## Estructura
- `migraciones/000` a `007`: se ejecutan en orden, una sola vez cada una.
- `seeds/01_datos_iniciales.sql`: productos y ubicaciones (necesario en cualquier entorno).
- `seeds/02_datos_prueba.sql`: datos ficticios, solo para pruebas locales.
- `verificar.sql`: consultas de comprobación con los resultados esperados en comentarios.
- `pruebas_restricciones.sql`: 8 sentencias que deben fallar.

## Crear la base y migrar (desde esta carpeta)
```bash
mysql -u root -p < migraciones/000_crear_base.sql
for f in migraciones/00[1-7]_*.sql; do
  mysql -u root -p --default-character-set=utf8mb4 fuente_de_oro < "$f" || break
done
mysql -u root -p --default-character-set=utf8mb4 fuente_de_oro < seeds/01_datos_iniciales.sql
```

## Si ya tenías la base con las migraciones 001 a 006
Aplica **solo la 007** antes de usar la versión nueva del backend (como administrador de MySQL: el usuario de la
aplicación no tiene permiso de ALTER):
```bash
mysql -u root -p --default-character-set=utf8mb4 fuente_de_oro < migraciones/007_idempotencia_entrega.sql
```
Agrega la columna `entrega.clave_idempotencia` (nula, con restricción única) y no toca ningún dato. Después, en
`GET /health/db` del backend debe aparecer `"ultima_migracion": "007"`. Si falta, la API avisa con el código `db_outdated`.

## Datos de prueba y verificación (solo local)
```bash
mysql -u root -p --default-character-set=utf8mb4 fuente_de_oro < seeds/02_datos_prueba.sql
mysql -u root -p --default-character-set=utf8mb4 -t fuente_de_oro < verificar.sql
mysql -u root -p --force --default-character-set=utf8mb4 fuente_de_oro < pruebas_restricciones.sql
```

## Reglas que quedan en el backend (no son restricciones de base de datos)
- Solo se registran entregas sobre pedidos ABIERTOS.
- Solo se cancela un pedido sin entregas.
- Advertencia (sin bloqueo) cuando una entrega deja el saldo del camión en negativo.
- Cada operación (compra, traslado, entrega) crea documento, líneas y movimientos en una sola transacción.

## Pendiente para migraciones futuras
- Anulación de compras, traslados y entregas por error de digitación (genera los movimientos inversos).
- Clave de idempotencia también en compras y traslados (hoy solo la tienen las entregas, desde la 007).
