-- 007: clave de idempotencia en las entregas.
-- Evita registrar dos veces la misma entrega cuando el celular reenvía la petición (doble toque, mala señal).
-- El cliente genera un identificador único por intento de entrega y lo envía en la cabecera Idempotency-Key;
-- si llega otra vez, la API devuelve la entrega ya registrada en lugar de crear otra.
-- (Las anulaciones, que antes se pensaban como 007, pasarán a ser una migración posterior.)
-- Ejecutar como administrador de MySQL (el usuario de la aplicación no tiene permiso de ALTER).

ALTER TABLE entrega
  ADD COLUMN clave_idempotencia VARCHAR(64) NULL AFTER observaciones,
  ADD UNIQUE KEY uq_entrega_clave_idempotencia (clave_idempotencia);

INSERT INTO schema_migraciones (version, descripcion)
VALUES ('007', 'Clave de idempotencia en entrega');
