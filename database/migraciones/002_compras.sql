-- 002: compras. Registrar una compra equivale a confirmarla (siempre llegan completas).

CREATE TABLE compra (
  id            INT UNSIGNED NOT NULL AUTO_INCREMENT,
  proveedor_id  INT UNSIGNED NOT NULL,
  fecha         DATE         NOT NULL,
  referencia    VARCHAR(60)  NULL,
  observaciones VARCHAR(500) NULL,
  creado_en     DATETIME     NOT NULL DEFAULT (UTC_TIMESTAMP()),
  PRIMARY KEY (id),
  KEY idx_compra_proveedor (proveedor_id),
  KEY idx_compra_fecha (fecha),
  CONSTRAINT fk_compra_proveedor FOREIGN KEY (proveedor_id)
    REFERENCES proveedor (id) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE detalle_compra (
  id                     INT UNSIGNED NOT NULL AUTO_INCREMENT,
  compra_id              INT UNSIGNED NOT NULL,
  producto_id            INT UNSIGNED NOT NULL,
  cantidad_bolsas        INT UNSIGNED NOT NULL,
  precio_compra_unitario DECIMAL(12,2) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_detalle_compra_producto (compra_id, producto_id),
  KEY idx_detalle_compra_producto (producto_id),
  CONSTRAINT fk_detalle_compra_compra FOREIGN KEY (compra_id)
    REFERENCES compra (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_detalle_compra_producto FOREIGN KEY (producto_id)
    REFERENCES producto (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT chk_detalle_compra_cantidad CHECK (cantidad_bolsas > 0),
  CONSTRAINT chk_detalle_compra_precio   CHECK (precio_compra_unitario >= 0)
) ENGINE=InnoDB;

INSERT INTO schema_migraciones (version, descripcion)
VALUES ('002', 'Compras y detalle de compras');
