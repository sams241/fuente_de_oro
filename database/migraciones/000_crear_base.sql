-- 000: crea la base de datos. Ejecutar como administrador de MySQL (p. ej. root).
-- Requiere MySQL 8.0.16 o superior (las restricciones CHECK se aplican desde esa versión).

CREATE DATABASE IF NOT EXISTS fuente_de_oro
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

-- Usuario de la aplicación con privilegios mínimos (recomendado para el backend).
-- No tiene DELETE ni DDL: en este modelo nada se borra y el esquema cambia solo con migraciones.
-- Descomenta, cambia la clave por una propia y NO la subas al repositorio.
--
-- CREATE USER 'fuente_app'@'localhost' IDENTIFIED BY 'CAMBIAR_ESTA_CLAVE';
-- GRANT SELECT, INSERT, UPDATE ON fuente_de_oro.* TO 'fuente_app'@'localhost';
