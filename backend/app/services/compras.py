"""Compras: registrar una compra = crear la compra, sus líneas Y la entrada a Bodega, todo o nada.

Las compras son inmutables (como el libro de movimientos): no se editan ni se borran. Un error de
digitación se corregirá con una anulación (migración futura), que genera los movimientos inversos.
"""
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.errors import AppError
from app.models import Compra, DetalleCompra, MovimientoInventario, Producto, Proveedor, Ubicacion
from app.schemas.compra import CompraCrear
from app.tiempo import hoy_colombia, momento_utc_para

UBICACION_ENTRADA = "Bodega"  # las compras siempre llegan a la bodega
_CENTAVOS = Decimal("0.01")


# ---------- validaciones de referencias ----------

def _proveedor_valido(db: Session, proveedor_id: int) -> Proveedor:
    proveedor = db.get(Proveedor, proveedor_id)
    if proveedor is None:
        raise AppError(422, "invalid_supplier", "El proveedor no existe.")
    if not proveedor.activo:
        raise AppError(422, "invalid_supplier", "El proveedor está inactivo.")
    return proveedor


def _productos_validos(db: Session, datos: CompraCrear) -> dict[int, Producto]:
    ids = [l.producto_id for l in datos.lineas]
    encontrados = {p.id: p for p in db.scalars(select(Producto).where(Producto.id.in_(ids)))}
    problemas = []
    for numero, linea in enumerate(datos.lineas, start=1):
        producto = encontrados.get(linea.producto_id)
        if producto is None:
            problemas.append({"linea": numero, "producto_id": linea.producto_id, "mensaje": "El producto no existe."})
        elif not producto.activo:
            problemas.append({"linea": numero, "producto_id": linea.producto_id, "mensaje": "El producto está inactivo."})
    if problemas:
        raise AppError(422, "invalid_products", "Hay productos que no se pueden comprar.", details=problemas)
    return encontrados


def _ubicacion_entrada(db: Session) -> int:
    ubicacion_id = db.scalar(select(Ubicacion.id).where(Ubicacion.nombre == UBICACION_ENTRADA))
    if ubicacion_id is None:
        raise AppError(
            500, "location_missing",
            f"Falta la ubicación '{UBICACION_ENTRADA}' en la base de datos. Carga seeds/01_datos_iniciales.sql.",
        )
    return ubicacion_id


# ---------- registrar ----------

def _crear_movimientos(db: Session, compra: Compra, ubicacion_id: int) -> None:
    """Una ENTRADA_COMPRA por línea, en la Bodega, con la fecha de negocio de la compra."""
    momento = momento_utc_para(compra.fecha)
    for detalle in compra.detalles:
        db.add(MovimientoInventario(
            fecha_hora=momento,
            producto_id=detalle.producto_id,
            ubicacion_id=ubicacion_id,
            cantidad=detalle.cantidad_bolsas,
            tipo="ENTRADA_COMPRA",
            detalle_compra_id=detalle.id,
        ))


def registrar(db: Session, datos: CompraCrear) -> Compra:
    proveedor = _proveedor_valido(db, datos.proveedor_id)
    productos = _productos_validos(db, datos)
    ubicacion_id = _ubicacion_entrada(db)

    try:
        compra = Compra(
            proveedor=proveedor,
            fecha=datos.fecha or hoy_colombia(),
            referencia=datos.referencia,
            observaciones=datos.observaciones,
        )
        for linea in datos.lineas:
            compra.detalles.append(DetalleCompra(
                producto=productos[linea.producto_id],
                cantidad_bolsas=linea.cantidad_bolsas,
                precio_compra_unitario=linea.precio_compra_unitario,
            ))
        db.add(compra)
        db.flush()  # asigna los ids de la compra y de sus líneas (aún sin confirmar)
        _crear_movimientos(db, compra, ubicacion_id)
        db.commit()  # único commit: compra + líneas + movimientos, o nada
    except Exception:
        db.rollback()
        raise
    return compra


# ---------- consultar ----------

def obtener(db: Session, compra_id: int) -> Compra:
    compra = db.scalar(
        select(Compra)
        .where(Compra.id == compra_id)
        .options(selectinload(Compra.detalles).selectinload(DetalleCompra.producto), selectinload(Compra.proveedor))
    )
    if compra is None:
        raise AppError(404, "purchase_not_found", "La compra no existe.")
    return compra


def _dinero(valor) -> Decimal:
    return Decimal(str(valor or 0)).quantize(_CENTAVOS)


def listar(db: Session, *, proveedor_id: int | None, desde: date | None, hasta: date | None, limit: int, offset: int):
    filtros = []
    if proveedor_id is not None:
        filtros.append(Compra.proveedor_id == proveedor_id)
    if desde is not None:
        filtros.append(Compra.fecha >= desde)
    if hasta is not None:
        filtros.append(Compra.fecha <= hasta)

    total = db.scalar(select(func.count()).select_from(Compra).where(*filtros))
    filas = db.execute(
        select(
            Compra.id, Compra.fecha, Compra.proveedor_id, Proveedor.nombre, Compra.referencia,
            func.count(DetalleCompra.id),
            func.sum(DetalleCompra.cantidad_bolsas),
            func.sum(DetalleCompra.cantidad_bolsas * DetalleCompra.precio_compra_unitario),
        )
        .join(Proveedor, Proveedor.id == Compra.proveedor_id)
        .join(DetalleCompra, DetalleCompra.compra_id == Compra.id)
        .where(*filtros)
        .group_by(Compra.id, Compra.fecha, Compra.proveedor_id, Proveedor.nombre, Compra.referencia)
        .order_by(Compra.fecha.desc(), Compra.id.desc())
        .limit(limit).offset(offset)
    ).all()
    items = [
        {
            "id": f[0], "fecha": f[1], "proveedor_id": f[2], "proveedor": f[3], "referencia": f[4],
            "lineas": int(f[5]), "total_bolsas": int(f[6]), "total_valor": _dinero(f[7]),
        }
        for f in filas
    ]
    return items, total
