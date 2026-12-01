-- 003: pedidos y entregas.
-- Reglas que NO se pueden expresar como restricción de base de datos y vive en el backend:
--   * solo se registran entregas sobre pedidos en estado ABIERTO;
--   * solo se cancela un pedido que no tiene entregas.

CREATE TABLE pedido (
  id            INT UNSIGNED NOT NULL AUTO_INCREMENT,
  tienda_id     INT UNSIGNED NOT NULL,
  fecha         DATE         NOT NULL,
  estado        ENUM('ABIERTO','CERRADO','CANCELADO') NOT NULL DEFAULT 'ABIERTO',
  observaciones VARCHAR(500) NULL,
  creado_en     DATETIME     NOT NULL DEFAULT (UTC_TIMESTAMP()),
  PRIMARY KEY (id),
  KEY idx_pedido_tienda (tienda_id),
  KEY idx_pedido_estado_fecha (estado, fecha),
  CONSTRAINT fk_pedido_tienda FOREIGN KEY (tienda_id)
    REFERENCES tienda (id) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE detalle_pedido (
  id                 INT UNSIGNED NOT NULL AUTO_INCREMENT,
  pedido_id          INT UNSIGNED NOT NULL,
  producto_id        INT UNSIGNED NOT NULL,
  cantidad_solicitada INT UNSIGNED NOT NULL,
  precio_acordado    DECIMAL(12,2) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_detalle_pedido_producto (pedido_id, producto_id),
  KEY idx_detalle_pedido_producto (producto_id),
  CONSTRAINT fk_detalle_pedido_pedido FOREIGN KEY (pedido_id)
    REFERENCES pedido (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_detalle_pedido_producto FOREIGN KEY (producto_id)
    REFERENCES producto (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT chk_detalle_pedido_cantidad CHECK (cantidad_solicitada > 0),
  CONSTRAINT chk_detalle_pedido_precio   CHECK (precio_acordado >= 0)
) ENGINE=InnoDB;

CREATE TABLE entrega (
  id            INT UNSIGNED NOT NULL AUTO_INCREMENT,
  pedido_id     INT UNSIGNED NOT NULL,
  fecha         DATE         NOT NULL,
  recibido_por  VARCHAR(120) NULL,
  observaciones VARCHAR(500) NULL,
  creado_en     DATETIME     NOT NULL DEFAULT (UTC_TIMESTAMP()),
  PRIMARY KEY (id),
  KEY idx_entrega_pedido (pedido_id),
  KEY idx_entrega_fecha (fecha),
  CONSTRAINT fk_entrega_pedido FOREIGN KEY (pedido_id)
    REFERENCES pedido (id) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB;

-- No hay tope respecto a lo pedido: se puede entregar más o menos.
CREATE TABLE detalle_entrega (
  id                    INT UNSIGNED NOT NULL AUTO_INCREMENT,
  entrega_id            INT UNSIGNED NOT NULL,
  detalle_pedido_id     INT UNSIGNED NOT NULL,
  cantidad_entregada    INT UNSIGNED NOT NULL,
  precio_venta_unitario DECIMAL(12,2) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_detalle_entrega_linea (entrega_id, detalle_pedido_id),
  KEY idx_detalle_entrega_detalle_pedido (detalle_pedido_id),
  CONSTRAINT fk_detalle_entrega_entrega FOREIGN KEY (entrega_id)
    REFERENCES entrega (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_detalle_entrega_detalle_pedido FOREIGN KEY (detalle_pedido_id)
    REFERENCES detalle_pedido (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT chk_detalle_entrega_cantidad CHECK (cantidad_entregada > 0),
  CONSTRAINT chk_detalle_entrega_precio   CHECK (precio_venta_unitario >= 0)
) ENGINE=InnoDB;

INSERT INTO schema_migraciones (version, descripcion)
VALUES ('003', 'Pedidos, detalle de pedidos, entregas y detalle de entregas');
