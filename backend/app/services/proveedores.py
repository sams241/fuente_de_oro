"""Lógica de negocio de proveedores. Mismo patrón que productos.

A diferencia de los productos, el nombre NO es único: dos proveedores pueden llamarse igual.
"""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import Proveedor


def _error_no_existe() -> AppError:
    return AppError(404, "supplier_not_found", "El proveedor no existe.")


def listar(db: Session, *, activo: bool | None, q: str | None, limit: int, offset: int):
    filtros = []
    if activo is not None:
        filtros.append(Proveedor.activo == activo)
    if q:
        filtros.append(Proveedor.nombre.contains(q, autoescape=True))  # % y _ se tratan como texto literal
    total = db.scalar(select(func.count()).select_from(Proveedor).where(*filtros))
    items = db.scalars(
        select(Proveedor).where(*filtros).order_by(Proveedor.nombre, Proveedor.id).limit(limit).offset(offset)
    ).all()
    return list(items), total


def obtener(db: Session, proveedor_id: int) -> Proveedor:
    proveedor = db.get(Proveedor, proveedor_id)
    if proveedor is None:
        raise _error_no_existe()
    return proveedor


def crear(db: Session, *, nombre: str, telefono: str | None, direccion: str | None) -> Proveedor:
    proveedor = Proveedor(nombre=nombre, telefono=telefono, direccion=direccion, activo=True)
    db.add(proveedor)
    db.commit()
    return proveedor


def actualizar(db: Session, proveedor_id: int, cambios: dict) -> Proveedor:
    """cambios: solo los campos que el cliente envió."""
    proveedor = obtener(db, proveedor_id)
    for campo, valor in cambios.items():
        setattr(proveedor, campo, valor)
    db.commit()
    return proveedor
