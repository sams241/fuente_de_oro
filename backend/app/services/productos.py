"""Lógica de negocio de productos. Patrón para proveedores y tiendas.

Los servicios no conocen HTTP: reciben la sesión y datos ya validados, y lanzan AppError.
Cada operación que escribe hace un único commit al final.
"""
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import Producto


def _error_no_existe() -> AppError:
    return AppError(404, "product_not_found", "El producto no existe.")


def _error_duplicado() -> AppError:
    return AppError(409, "duplicate_name", "Ya existe un producto con ese nombre.")


def _nombre_en_uso(db: Session, nombre: str, excluir_id: int | None = None) -> bool:
    consulta = select(Producto.id).where(func.lower(Producto.nombre) == nombre.lower())
    if excluir_id is not None:
        consulta = consulta.where(Producto.id != excluir_id)
    return db.scalar(consulta) is not None


def listar(db: Session, *, activo: bool | None, q: str | None, limit: int, offset: int):
    filtros = []
    if activo is not None:
        filtros.append(Producto.activo == activo)
    if q:
        filtros.append(Producto.nombre.contains(q, autoescape=True))  # % y _ se tratan como texto literal
    total = db.scalar(select(func.count()).select_from(Producto).where(*filtros))
    items = db.scalars(
        select(Producto).where(*filtros).order_by(Producto.nombre, Producto.id).limit(limit).offset(offset)
    ).all()
    return list(items), total


def obtener(db: Session, producto_id: int) -> Producto:
    producto = db.get(Producto, producto_id)
    if producto is None:
        raise _error_no_existe()
    return producto


def crear(db: Session, *, nombre: str, descripcion: str | None) -> Producto:
    if _nombre_en_uso(db, nombre):
        raise _error_duplicado()
    producto = Producto(nombre=nombre, descripcion=descripcion, activo=True)
    db.add(producto)
    _confirmar(db)
    return producto


def actualizar(db: Session, producto_id: int, cambios: dict) -> Producto:
    """cambios: solo los campos que el cliente envió (puede incluir nombre, descripcion, activo)."""
    producto = obtener(db, producto_id)
    if "nombre" in cambios and _nombre_en_uso(db, cambios["nombre"], excluir_id=producto_id):
        raise _error_duplicado()
    for campo, valor in cambios.items():
        setattr(producto, campo, valor)
    _confirmar(db)
    return producto


def _confirmar(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError:
        # Carrera entre dos peticiones, o duplicado que MySQL detecta y la pre-validación no
        # (MySQL ignora mayúsculas y tildes en el nombre: "Pica" = "píca").
        db.rollback()
        raise _error_duplicado()
