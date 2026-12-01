-- 006: vistas de consulta (no almacenan datos; se calculan sobre los movimientos y las entregas).

-- Existencias por producto y ubicación (incluye combinaciones sin movimientos, en 0).
CREATE VIEW v_existencias AS
SELECT p.id     AS producto_id,
       p.nombre AS producto,
       u.id     AS ubicacion_id,
       u.nombre AS ubicacion,
       CAST(COALESCE(SUM(m.cantidad), 0) AS SIGNED) AS bolsas
FROM producto p
CROSS JOIN ubicacion u
LEFT JOIN movimiento_inventario m
       ON m.producto_id = p.id AND m.ubicacion_id = u.id
GROUP BY p.id, p.nombre, u.id, u.nombre;

-- Saldos negativos (se permiten con advertencia; esta vista sirve para corregirlos).
CREATE VIEW v_saldos_negativos AS
SELECT * FROM v_existencias WHERE bolsas < 0;

-- Una fila por línea de pedido, con lo entregado y lo pendiente.
-- cantidad_pendiente negativa = se entregó de más.
CREATE VIEW v_pedido_lineas AS
SELECT pe.id AS pedido_id,
       pe.fecha,
       pe.estado,
       t.id  AS tienda_id,
       t.nombre AS tienda,
       dp.id AS detalle_pedido_id,
       p.id  AS producto_id,
       p.nombre AS producto,
       dp.cantidad_solicitada,
       dp.precio_acordado,
       CAST(COALESCE(SUM(de.cantidad_entregada), 0) AS SIGNED) AS cantidad_entregada,
       CAST(dp.cantidad_solicitada AS SIGNED)
         - CAST(COALESCE(SUM(de.cantidad_entregada), 0) AS SIGNED) AS cantidad_pendiente
FROM pedido pe
JOIN tienda t          ON t.id = pe.tienda_id
JOIN detalle_pedido dp ON dp.pedido_id = pe.id
JOIN producto p        ON p.id = dp.producto_id
LEFT JOIN detalle_entrega de ON de.detalle_pedido_id = dp.id
GROUP BY pe.id, pe.fecha, pe.estado, t.id, t.nombre, dp.id, p.id, p.nombre,
         dp.cantidad_solicitada, dp.precio_acordado;

-- Ventas: una fila por línea entregada, con el precio real de la entrega.
CREATE VIEW v_ventas_detalle AS
SELECT e.fecha AS fecha_entrega,
       e.id    AS entrega_id,
       pe.id   AS pedido_id,
       t.id    AS tienda_id,
       t.nombre AS tienda,
       p.id    AS producto_id,
       p.nombre AS producto,
       de.cantidad_entregada AS bolsas,
       de.precio_venta_unitario,
       de.cantidad_entregada * de.precio_venta_unitario AS total
FROM detalle_entrega de
JOIN entrega e         ON e.id = de.entrega_id
JOIN detalle_pedido dp ON dp.id = de.detalle_pedido_id
JOIN pedido pe         ON pe.id = dp.pedido_id
JOIN tienda t          ON t.id = pe.tienda_id
JOIN producto p        ON p.id = dp.producto_id;

INSERT INTO schema_migraciones (version, descripcion)
VALUES ('006', 'Vistas: existencias, saldos negativos, líneas de pedido y ventas');
