-- 001: control de migraciones y catálogos (usuario, producto, ubicación, proveedor, tienda).
-- Las horas se guardan en UTC; la aplicación las muestra en America/Bogota.

CREATE TABLE schema_migraciones (
  version     VARCHAR(10)  NOT NULL,
  descripcion VARCHAR(200) NOT NULL,
  aplicada_en DATETIME     NOT NULL DEFAULT (UTC_TIMESTAMP()),
  PRIMARY KEY (version)
) ENGINE=InnoDB;

CREATE TABLE usuario (
  id             INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nombre_usuario VARCHAR(50)  NOT NULL,
  password_hash  VARCHAR(255) NOT NULL,
  activo         TINYINT(1)   NOT NULL DEFAULT 1,
  creado_en      DATETIME     NOT NULL DEFAULT (UTC_TIMESTAMP()),
  PRIMARY KEY (id),
  UNIQUE KEY uq_usuario_nombre (nombre_usuario),
  CONSTRAINT chk_usuario_activo CHECK (activo IN (0, 1))
) ENGINE=InnoDB;

CREATE TABLE producto (
  id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nombre      VARCHAR(50)  NOT NULL,
  descripcion VARCHAR(255) NULL,
  activo      TINYINT(1)   NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  UNIQUE KEY uq_producto_nombre (nombre),
  CONSTRAINT chk_producto_activo CHECK (activo IN (0, 1))
) ENGINE=InnoDB;

CREATE TABLE ubicacion (
  id     INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nombre VARCHAR(50)  NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_ubicacion_nombre (nombre)
) ENGINE=InnoDB;

CREATE TABLE proveedor (
  id        INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nombre    VARCHAR(120) NOT NULL,
  telefono  VARCHAR(30)  NULL,
  direccion VARCHAR(255) NULL,
  activo    TINYINT(1)   NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  KEY idx_proveedor_nombre (nombre),
  CONSTRAINT chk_proveedor_activo CHECK (activo IN (0, 1))
) ENGINE=InnoDB;

CREATE TABLE tienda (
  id        INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nombre    VARCHAR(120) NOT NULL,
  contacto  VARCHAR(120) NULL,
  telefono  VARCHAR(30)  NULL,
  direccion VARCHAR(255) NULL,
  activo    TINYINT(1)   NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  KEY idx_tienda_nombre (nombre),
  CONSTRAINT chk_tienda_activo CHECK (activo IN (0, 1))
) ENGINE=InnoDB;

INSERT INTO schema_migraciones (version, descripcion)
VALUES ('001', 'Catálogos: usuario, producto, ubicación, proveedor, tienda');
