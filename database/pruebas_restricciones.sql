-- Cada sentencia DEBE FALLAR. Ejecutar con la opción --force para que continúe tras cada error:
--   mysql --force --default-character-set=utf8mb4 -u root -p fuente_de_oro < pruebas_restricciones.sql
-- Se esperan 8 errores (el código esperado va en el comentario de cada prueba).
-- Requiere los datos de prueba (seeds/02_datos_prueba.sql).

-- 1) Cantidad cero en una compra -> error 3819 (CHECK)
INSERT INTO detalle_compra (compra_id, producto_id, cantidad_bolsas, precio_compra_unitario)
SELECT (SELECT MIN(id) FROM compra), (SELECT id FROM producto WHERE nombre = 'Pica'), 0, 1000;

-- 2) Precio de compra negativo -> error 3819 (CHECK)
INSERT INTO detalle_compra (compra_id, producto_id, cantidad_bolsas, precio_compra_unitario)
SELECT (SELECT MIN(id) FROM compra), (SELECT id FROM producto WHERE nombre = 'Pica'), 5, -1;

-- 3) El mismo producto dos veces en la misma compra -> error 1062 (UNIQUE)
INSERT INTO detalle_compra (compra_id, producto_id, cantidad_bolsas, precio_compra_unitario)
SELECT (SELECT MIN(id) FROM compra), (SELECT id FROM producto WHERE nombre = 'Primera'), 5, 1000;

-- 4) Traslado con origen igual a destino -> error 3819 (CHECK)
INSERT INTO traslado (fecha, ubicacion_origen_id, ubicacion_destino_id)
SELECT '2026-11-04', id, id FROM ubicacion WHERE nombre = 'Bodega';

-- 5) Movimiento con dos referencias de origen -> error 3819 (CHECK)
INSERT INTO movimiento_inventario
  (producto_id, ubicacion_id, cantidad, tipo, detalle_compra_id, detalle_entrega_id)
SELECT (SELECT id FROM producto WHERE nombre = 'Pica'), (SELECT id FROM ubicacion WHERE nombre = 'Bodega'),
       5, 'ENTRADA_COMPRA', (SELECT MIN(id) FROM detalle_compra), (SELECT MIN(id) FROM detalle_entrega);

-- 6) Entrada con cantidad negativa (signo incoherente con el tipo) -> error 3819 (CHECK)
INSERT INTO movimiento_inventario (producto_id, ubicacion_id, cantidad, tipo, detalle_compra_id)
SELECT (SELECT id FROM producto WHERE nombre = 'Pica'), (SELECT id FROM ubicacion WHERE nombre = 'Bodega'),
       -5, 'ENTRADA_COMPRA', (SELECT MIN(id) FROM detalle_compra);

-- 7) Segundo movimiento para la misma línea de compra (doble descuento/suma) -> error 1062 (UNIQUE)
INSERT INTO movimiento_inventario (producto_id, ubicacion_id, cantidad, tipo, detalle_compra_id)
SELECT dc.producto_id, (SELECT id FROM ubicacion WHERE nombre = 'Bodega'), dc.cantidad_bolsas,
       'ENTRADA_COMPRA', dc.id
FROM detalle_compra dc WHERE dc.id = (SELECT MIN(id) FROM detalle_compra);

-- 8) Borrar un producto que tiene movimientos -> error 1451 (clave foránea)
DELETE FROM producto WHERE nombre = 'Primera';
