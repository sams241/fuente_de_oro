"""Lógica de negocio de tiendas (clientes). Mismo patrón que productos y proveedores.

El nombre NO es único: dos tiendas pueden llamarse igual (p. ej. en barrios distintos).
"""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import Tienda


def _error_no_existe() -> AppError:
    return AppError(404, "store_not_found", "La tienda no existe.")


def listar(db: Session, *, activo: bool | None, q: str | None, limit: int, offset: int):
    filtros = []
    if activo is not None:
        filtros.append(Tienda.activo == activo)
    if q:
        filtros.append(Tienda.nombre.contains(q, autoescape=True))  # % y _ se tratan como texto literal
    total = db.scalar(select(func.count()).select_from(Tienda).where(*filtros))
    items = db.scalars(
        select(Tienda).where(*filtros).order_by(Tienda.nombre, Tienda.id).limit(limit).offset(offset)
    ).all()
    return list(items), total


def obtener(db: Session, tienda_id: int) -> Tienda:
    tienda = db.get(Tienda, tienda_id)
    if tienda is None:
        raise _error_no_existe()
    return tienda


def crear(
    db: Session, *, nombre: str, contacto: str | None, telefono: str | None, direccion: str | None
) -> Tienda:
    tienda = Tienda(nombre=nombre, contacto=contacto, telefono=telefono, direccion=direccion, activo=True)
    db.add(tienda)
    db.commit()
    return tienda


def actualizar(db: Session, tienda_id: int, cambios: dict) -> Tienda:
    """cambios: solo los campos que el cliente envió."""
    tienda = obtener(db, tienda_id)
    for campo, valor in cambios.items():
        setattr(tienda, campo, valor)
    db.commit()
    return tienda
