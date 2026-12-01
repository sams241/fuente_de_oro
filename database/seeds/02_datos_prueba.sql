-- Datos FICTICIOS solo para pruebas locales. No cargar en producción.
-- Requiere haber cargado 01_datos_iniciales.sql.
SET NAMES utf8mb4;

SET @bodega := (SELECT id FROM ubicacion WHERE nombre = 'Bodega');
SET @camion := (SELECT id FROM ubicacion WHERE nombre = 'Camión');

INSERT INTO proveedor (nombre, telefono) VALUES
  ('Proveedor Demo Llanos', '3000000001'),
  ('Proveedor Demo Meta',   '3000000002');

INSERT INTO tienda (nombre, contacto, telefono) VALUES
  ('Tienda Demo El Centro',   'Contacto Demo 1', '3100000001'),
  ('Tienda Demo La Esquina',  'Contacto Demo 2', '3100000002'),
  ('Tienda Demo Barrio Norte','Contacto Demo 3', '3100000003');

-- Compra: 100 Primera, 60 Extra, 80 Segunda -> entran a Bodega.
INSERT INTO compra (proveedor_id, fecha, referencia)
SELECT id, '2026-11-02', 'DEMO-C-001' FROM proveedor WHERE nombre = 'Proveedor Demo Llanos';
SET @compra := LAST_INSERT_ID();

INSERT INTO detalle_compra (compra_id, producto_id, cantidad_bolsas, precio_compra_unitario)
SELECT @compra, p.id, v.cantidad, v.precio
FROM (SELECT 'Primera' AS nombre, 100 AS cantidad, 18000.00 AS precio
      UNION ALL SELECT 'Extra',   60, 24000.00
      UNION ALL SELECT 'Segunda', 80, 14000.00) v
JOIN producto p ON p.nombre = v.nombre;

INSERT INTO movimiento_inventario (fecha_hora, producto_id, ubicacion_id, cantidad, tipo, detalle_compra_id)
SELECT '2026-11-02 14:00:00', dc.producto_id, @bodega, dc.cantidad_bolsas, 'ENTRADA_COMPRA', dc.id
FROM detalle_compra dc WHERE dc.compra_id = @compra;

-- Traslado Bodega -> Camión: 40 Primera, 30 Extra (dos movimientos por línea).
INSERT INTO traslado (fecha, ubicacion_origen_id, ubicacion_destino_id)
VALUES ('2026-11-03', @bodega, @camion);
SET @traslado := LAST_INSERT_ID();

INSERT INTO detalle_traslado (traslado_id, producto_id, cantidad)
SELECT @traslado, p.id, v.cantidad
FROM (SELECT 'Primera' AS nombre, 40 AS cantidad UNION ALL SELECT 'Extra', 30) v
JOIN producto p ON p.nombre = v.nombre;

INSERT INTO movimiento_inventario (fecha_hora, producto_id, ubicacion_id, cantidad, tipo, detalle_traslado_id)
SELECT '2026-11-03 06:00:00', dt.producto_id, @bodega, -dt.cantidad, 'TRASLADO_SALIDA', dt.id
FROM detalle_traslado dt WHERE dt.traslado_id = @traslado;

INSERT INTO movimiento_inventario (fecha_hora, producto_id, ubicacion_id, cantidad, tipo, detalle_traslado_id)
SELECT '2026-11-03 06:00:00', dt.producto_id, @camion, dt.cantidad, 'TRASLADO_ENTRADA', dt.id
FROM detalle_traslado dt WHERE dt.traslado_id = @traslado;

-- Pedido: 50 Primera a 20000 y 20 Extra a 26000.
INSERT INTO pedido (tienda_id, fecha)
SELECT id, '2026-11-03' FROM tienda WHERE nombre = 'Tienda Demo El Centro';
SET @pedido := LAST_INSERT_ID();

INSERT INTO detalle_pedido (pedido_id, producto_id, cantidad_solicitada, precio_acordado)
SELECT @pedido, p.id, v.cantidad, v.precio
FROM (SELECT 'Primera' AS nombre, 50 AS cantidad, 20000.00 AS precio
      UNION ALL SELECT 'Extra', 20, 26000.00) v
JOIN producto p ON p.nombre = v.nombre;

-- Entrega parcial: 30 Primera a 20000 y 20 Extra a 25000 (precio negociado a la baja).
INSERT INTO entrega (pedido_id, fecha, recibido_por) VALUES (@pedido, '2026-11-03', 'Persona Demo');
SET @entrega := LAST_INSERT_ID();

INSERT INTO detalle_entrega (entrega_id, detalle_pedido_id, cantidad_entregada, precio_venta_unitario)
SELECT @entrega, dp.id, v.cantidad, v.precio
FROM (SELECT 'Primera' AS nombre, 30 AS cantidad, 20000.00 AS precio
      UNION ALL SELECT 'Extra', 20, 25000.00) v
JOIN producto p ON p.nombre = v.nombre
JOIN detalle_pedido dp ON dp.pedido_id = @pedido AND dp.producto_id = p.id;

INSERT INTO movimiento_inventario (fecha_hora, producto_id, ubicacion_id, cantidad, tipo, detalle_entrega_id)
SELECT '2026-11-03 10:30:00', dp.producto_id, @camion, -de.cantidad_entregada, 'SALIDA_ENTREGA', de.id
FROM detalle_entrega de
JOIN detalle_pedido dp ON dp.id = de.detalle_pedido_id
WHERE de.entrega_id = @entrega;
