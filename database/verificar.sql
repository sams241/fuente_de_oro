-- Verificación después de migrar y cargar datos. Ejecutar sobre la base fuente_de_oro.
SET NAMES utf8mb4;

-- 1) Migraciones aplicadas (esperado: 001 a 006).
SELECT version, descripcion FROM schema_migraciones ORDER BY version;

-- 2) Tablas y vistas (esperado: 15 tablas con schema_migraciones, 4 vistas).
SHOW FULL TABLES;

-- 3) Existencias con los datos de prueba:
--    Bodega: Primera 60, Extra 30, Segunda 80, Pica 0
--    Camión: Primera 10, Extra 10, Segunda 0, Pica 0
SELECT * FROM v_existencias ORDER BY ubicacion, producto;

-- 4) Saldos negativos (esperado: ninguna fila).
SELECT * FROM v_saldos_negativos;

-- 5) Pendiente del pedido de prueba (esperado: Primera 20 pendientes, Extra 0).
SELECT pedido_id, producto, cantidad_solicitada, cantidad_entregada, cantidad_pendiente
FROM v_pedido_lineas ORDER BY producto;

-- 6) Ventas (esperado: Primera 600000, Extra 500000; total 1100000).
SELECT producto, bolsas, precio_venta_unitario, total FROM v_ventas_detalle;
SELECT SUM(total) AS ventas_totales FROM v_ventas_detalle;

-- 7) Integridad: cada línea de compra y de entrega tiene exactamente un movimiento,
--    y cada línea de traslado tiene dos (esperado: 0 filas en cada consulta).
SELECT dc.id FROM detalle_compra dc
LEFT JOIN movimiento_inventario m ON m.detalle_compra_id = dc.id WHERE m.id IS NULL;
SELECT de.id FROM detalle_entrega de
LEFT JOIN movimiento_inventario m ON m.detalle_entrega_id = de.id WHERE m.id IS NULL;
SELECT dt.id FROM detalle_traslado dt
LEFT JOIN movimiento_inventario m ON m.detalle_traslado_id = dt.id
GROUP BY dt.id HAVING COUNT(m.id) <> 2;
