-- Datos necesarios para operar (se cargan también en producción).
SET NAMES utf8mb4;

INSERT INTO producto (nombre, descripcion) VALUES
  ('Pica',     'Plátano llanero tipo pica'),
  ('Segunda',  'Plátano llanero de segunda'),
  ('Primera',  'Plátano llanero de primera'),
  ('Extra',    'Plátano llanero extra');

INSERT INTO ubicacion (nombre) VALUES ('Bodega'), ('Camión');

-- El usuario administrador NO se crea aquí: la contraseña debe guardarse con hash
-- desde el backend (se hará con un script en la fase de la API).
