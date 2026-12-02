"""Crea (o restablece la contraseña de) el usuario administrador.

Uso, desde la carpeta backend/ y con el entorno virtual activo:
    python -m scripts.crear_admin                      # crea el usuario "admin"
    python -m scripts.crear_admin --usuario samuel     # crea otro nombre de usuario
    python -m scripts.crear_admin --restablecer        # cambia la contraseña de un usuario que ya existe

La contraseña se pide por teclado (no se muestra) y se guarda solo como hash argon2id.
Restablecerla invalida todas las sesiones abiertas de ese usuario.
"""
import argparse
import getpass
import sys

from sqlalchemy import select

from app.database import get_session_factory
from app.models import Usuario
from app.security import USUARIO_VALIDO, hash_password, validar_password


def _pedir_password(nombre: str) -> str | None:
    clave = getpass.getpass("Contraseña nueva (no se muestra): ")
    problema = validar_password(clave, nombre)
    if problema:
        print(f"Error: {problema}")
        return None
    if getpass.getpass("Repite la contraseña: ") != clave:
        print("Error: las contraseñas no coinciden.")
        return None
    return clave


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Crea o restablece el usuario administrador.")
    parser.add_argument("--usuario", default="admin", help="nombre de usuario (por defecto: admin)")
    parser.add_argument("--restablecer", action="store_true", help="cambia la contraseña de un usuario existente")
    args = parser.parse_args(argv)

    nombre = args.usuario.strip().lower()
    if not USUARIO_VALIDO.fullmatch(nombre):
        print("Error: el usuario debe tener de 3 a 50 caracteres: letras minúsculas, números, punto, guion o guion bajo.")
        return 1

    with get_session_factory()() as db:
        existente = db.scalar(select(Usuario).where(Usuario.nombre_usuario == nombre))
        if existente and not args.restablecer:
            print(f"Error: el usuario '{nombre}' ya existe. Usa --restablecer para cambiar su contraseña.")
            return 1
        if not existente and args.restablecer:
            print(f"Error: el usuario '{nombre}' no existe. Ejecuta el comando sin --restablecer para crearlo.")
            return 1

        clave = _pedir_password(nombre)
        if clave is None:
            return 1

        if existente:
            existente.password_hash = hash_password(clave)
            existente.activo = True
            accion = "actualizada (las sesiones anteriores quedaron invalidadas)"
        else:
            db.add(Usuario(nombre_usuario=nombre, password_hash=hash_password(clave), activo=True))
            accion = "creado"
        db.commit()

    print(f"Listo: usuario '{nombre}' {accion}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
