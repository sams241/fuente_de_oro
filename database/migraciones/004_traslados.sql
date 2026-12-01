-- 004: traslados entre ubicaciones (en la práctica, Bodega -> Camión).

CREATE TABLE traslado (
  id                   INT UNSIGNED NOT NULL AUTO_INCREMENT,
  fecha                DATE         NOT NULL,
  ubicacion_origen_id  INT UNSIGNED NOT NULL,
  ubicacion_destino_id INT UNSIGNED NOT NULL,
  observaciones        VARCHAR(500) NULL,
  creado_en            DATETIME     NOT NULL DEFAULT (UTC_TIMESTAMP()),
  PRIMARY KEY (id),
  KEY idx_traslado_origen (ubicacion_origen_id),
  KEY idx_traslado_destino (ubicacion_destino_id),
  KEY idx_traslado_fecha (fecha),
  CONSTRAINT fk_traslado_origen FOREIGN KEY (ubicacion_origen_id)
    REFERENCES ubicacion (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_traslado_destino FOREIGN KEY (ubicacion_destino_id)
    REFERENCES ubicacion (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT chk_traslado_ubicaciones CHECK (ubicacion_origen_id <> ubicacion_destino_id)
) ENGINE=InnoDB;

CREATE TABLE detalle_traslado (
  id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  traslado_id INT UNSIGNED NOT NULL,
  producto_id INT UNSIGNED NOT NULL,
  cantidad    INT UNSIGNED NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_detalle_traslado_producto (traslado_id, producto_id),
  KEY idx_detalle_traslado_producto (producto_id),
  CONSTRAINT fk_detalle_traslado_traslado FOREIGN KEY (traslado_id)
    REFERENCES traslado (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_detalle_traslado_producto FOREIGN KEY (producto_id)
    REFERENCES producto (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT chk_detalle_traslado_cantidad CHECK (cantidad > 0)
) ENGINE=InnoDB;

INSERT INTO schema_migraciones (version, descripcion)
VALUES ('004', 'Traslados y detalle de traslados');
