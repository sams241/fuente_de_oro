-- 005: libro único de movimientos de inventario (una fila por producto y ubicación).
-- Existencias = suma de `cantidad` por producto y ubicación. Los movimientos no se editan ni se borran.
-- Cantidad con signo: entradas positivas, salidas negativas.

CREATE TABLE movimiento_inventario (
  id                  BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  fecha_hora          DATETIME     NOT NULL DEFAULT (UTC_TIMESTAMP()),
  producto_id         INT UNSIGNED NOT NULL,
  ubicacion_id        INT UNSIGNED NOT NULL,
  cantidad            INT          NOT NULL,
  tipo                ENUM('ENTRADA_COMPRA','SALIDA_ENTREGA','TRASLADO_SALIDA','TRASLADO_ENTRADA') NOT NULL,
  detalle_compra_id   INT UNSIGNED NULL,
  detalle_entrega_id  INT UNSIGNED NULL,
  detalle_traslado_id INT UNSIGNED NULL,
  PRIMARY KEY (id),
  KEY idx_mov_producto_ubicacion (producto_id, ubicacion_id),
  KEY idx_mov_fecha (fecha_hora),
  -- Cada línea de origen genera sus movimientos una sola vez (evita descontar o sumar dos veces).
  UNIQUE KEY uq_mov_detalle_compra (detalle_compra_id),
  UNIQUE KEY uq_mov_detalle_entrega (detalle_entrega_id),
  UNIQUE KEY uq_mov_detalle_traslado_tipo (detalle_traslado_id, tipo),
  CONSTRAINT fk_mov_producto FOREIGN KEY (producto_id)
    REFERENCES producto (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_mov_ubicacion FOREIGN KEY (ubicacion_id)
    REFERENCES ubicacion (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_mov_detalle_compra FOREIGN KEY (detalle_compra_id)
    REFERENCES detalle_compra (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_mov_detalle_entrega FOREIGN KEY (detalle_entrega_id)
    REFERENCES detalle_entrega (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_mov_detalle_traslado FOREIGN KEY (detalle_traslado_id)
    REFERENCES detalle_traslado (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  -- Exactamente una referencia de origen.
  CONSTRAINT chk_mov_una_referencia CHECK (
    (detalle_compra_id IS NOT NULL) + (detalle_entrega_id IS NOT NULL) + (detalle_traslado_id IS NOT NULL) = 1
  ),
  -- El tipo debe coincidir con la referencia y con el signo de la cantidad.
  CONSTRAINT chk_mov_tipo_coherente CHECK (
       (tipo = 'ENTRADA_COMPRA'   AND detalle_compra_id   IS NOT NULL AND cantidad > 0)
    OR (tipo = 'SALIDA_ENTREGA'   AND detalle_entrega_id  IS NOT NULL AND cantidad < 0)
    OR (tipo = 'TRASLADO_SALIDA'  AND detalle_traslado_id IS NOT NULL AND cantidad < 0)
    OR (tipo = 'TRASLADO_ENTRADA' AND detalle_traslado_id IS NOT NULL AND cantidad > 0)
  )
) ENGINE=InnoDB;

INSERT INTO schema_migraciones (version, descripcion)
VALUES ('005', 'Libro de movimientos de inventario');
