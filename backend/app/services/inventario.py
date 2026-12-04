"""Consultas de existencias sobre el libro de movimientos (existencias = suma de movimientos)."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import MovimientoInventario


def saldos(db: Session, ubicacion_id: int, producto_ids: list[int]) -> dict[int, int]:
    """Bolsas disponibles por producto en una ubicación. Un producto sin movimientos tiene saldo 0."""
    filas = db.execute(
        select(MovimientoInventario.producto_id, func.sum(MovimientoInventario.cantidad))
        .where(MovimientoInventario.ubicacion_id == ubicacion_id, MovimientoInventario.producto_id.in_(producto_ids))
        .group_by(MovimientoInventario.producto_id)
    ).all()
    resultado = {pid: 0 for pid in producto_ids}
    resultado.update({fila[0]: int(fila[1]) for fila in filas})
    return resultado


def advertencias_saldo(db: Session, ubicacion_id: int, lineas: list[tuple[int, str, int]]) -> list[dict]:
    """Líneas que dejarían saldo negativo en la ubicación.

    lineas: [(producto_id, nombre_del_producto, cantidad_que_sale), ...] (se numeran desde 1).
    Compartida por traslados (origen) y entregas (camión) para que la regla sea idéntica.
    """
    disponibles = saldos(db, ubicacion_id, [l[0] for l in lineas])
    avisos = []
    for numero, (producto_id, nombre, cantidad) in enumerate(lineas, start=1):
        disponible = disponibles[producto_id]
        resultante = disponible - cantidad
        if resultante < 0:
            avisos.append({
                "linea": numero, "producto_id": producto_id, "producto": nombre,
                "disponible": disponible, "solicitado": cantidad, "saldo_resultante": resultante,
            })
    return avisos


# ---------- consultas de lectura (endpoints de inventario) ----------

from datetime import date, datetime, time, timedelta, timezone  # noqa: E402

from app.errors import AppError  # noqa: E402
from app.models import (  # noqa: E402
    DetalleCompra, DetalleEntrega, DetalleTraslado, Producto, Ubicacion,
)
from app.tiempo import COLOMBIA  # noqa: E402


def _mapa_saldos(db: Session) -> dict[tuple[int, int], int]:
    filas = db.execute(
        select(MovimientoInventario.producto_id, MovimientoInventario.ubicacion_id, func.sum(MovimientoInventario.cantidad))
        .group_by(MovimientoInventario.producto_id, MovimientoInventario.ubicacion_id)
    ).all()
    return {(f[0], f[1]): int(f[2]) for f in filas}


def existencias(db: Session) -> dict:
    """Saldo por producto y ubicación. Muestra los productos activos y, aunque estén inactivos, los que aún tengan saldo."""
    productos = db.scalars(select(Producto).order_by(Producto.nombre, Producto.id)).all()
    ubicaciones = db.scalars(select(Ubicacion).order_by(Ubicacion.id)).all()
    mapa = _mapa_saldos(db)

    items = []
    for p in productos:
        por_ubicacion = [
            {"ubicacion_id": u.id, "ubicacion": u.nombre, "bolsas": mapa.get((p.id, u.id), 0)} for u in ubicaciones
        ]
        total = sum(x["bolsas"] for x in por_ubicacion)
        if p.activo or any(x["bolsas"] != 0 for x in por_ubicacion):
            items.append({"producto_id": p.id, "producto": p.nombre, "activo": p.activo,
                          "por_ubicacion": por_ubicacion, "total": total})
    totales = [
        {"ubicacion_id": u.id, "ubicacion": u.nombre, "bolsas": sum(i["por_ubicacion"][k]["bolsas"] for i in items)}
        for k, u in enumerate(ubicaciones)
    ]
    return {"items": items, "totales_por_ubicacion": totales, "total_general": sum(i["total"] for i in items)}


def saldos_negativos(db: Session) -> list[dict]:
    nombres_p = {p.id: p.nombre for p in db.scalars(select(Producto))}
    nombres_u = {u.id: u.nombre for u in db.scalars(select(Ubicacion))}
    negativos = [
        {"producto_id": p, "producto": nombres_p[p], "ubicacion_id": u, "ubicacion": nombres_u[u], "bolsas": b}
        for (p, u), b in _mapa_saldos(db).items() if b < 0
    ]
    return sorted(negativos, key=lambda x: (x["producto"], x["ubicacion_id"]))


def _limites_utc(desde: date | None, hasta: date | None) -> tuple[datetime | None, datetime | None]:
    """Un rango de DÍAS de Colombia -> [inicio, fin) en UTC sin zona (como se guardan los movimientos)."""
    def utc(d: date) -> datetime:
        return datetime.combine(d, time(0, 0), tzinfo=COLOMBIA).astimezone(timezone.utc).replace(tzinfo=None)
    return (utc(desde) if desde else None, utc(hasta + timedelta(days=1)) if hasta else None)


def movimientos(db: Session, *, producto_id: int | None, ubicacion_id: int | None, tipo: str | None,
                desde: date | None, hasta: date | None, limit: int, offset: int) -> dict:
    if desde and hasta and desde > hasta:
        raise AppError(422, "invalid_range", "'desde' no puede ser posterior a 'hasta'.")
    inicio, fin = _limites_utc(desde, hasta)
    M = MovimientoInventario
    filtros = []
    if producto_id is not None:
        filtros.append(M.producto_id == producto_id)
    if ubicacion_id is not None:
        filtros.append(M.ubicacion_id == ubicacion_id)
    if tipo is not None:
        filtros.append(M.tipo == tipo)
    if inicio is not None:
        filtros.append(M.fecha_hora >= inicio)
    if fin is not None:
        filtros.append(M.fecha_hora < fin)

    total = db.scalar(select(func.count()).select_from(M).where(*filtros))
    filas = db.execute(
        select(M.id, M.fecha_hora, M.tipo, M.producto_id, Producto.nombre, M.ubicacion_id, Ubicacion.nombre, M.cantidad,
               DetalleCompra.compra_id, DetalleEntrega.entrega_id, DetalleTraslado.traslado_id)
        .join(Producto, Producto.id == M.producto_id)
        .join(Ubicacion, Ubicacion.id == M.ubicacion_id)
        .outerjoin(DetalleCompra, DetalleCompra.id == M.detalle_compra_id)
        .outerjoin(DetalleEntrega, DetalleEntrega.id == M.detalle_entrega_id)
        .outerjoin(DetalleTraslado, DetalleTraslado.id == M.detalle_traslado_id)
        .where(*filtros)
        .order_by(M.fecha_hora.desc(), M.id.desc())
        .limit(limit).offset(offset)
    ).all()

    items = []
    for f in filas:
        if f[8] is not None:
            documento = {"tipo": "compra", "id": f[8]}
        elif f[9] is not None:
            documento = {"tipo": "entrega", "id": f[9]}
        else:
            documento = {"tipo": "traslado", "id": f[10]}
        items.append({
            "id": f[0], "fecha_hora": f[1], "fecha": f[1].replace(tzinfo=timezone.utc).astimezone(COLOMBIA).date(),
            "tipo": f[2], "producto_id": f[3], "producto": f[4], "ubicacion_id": f[5], "ubicacion": f[6],
            "cantidad": f[7], "documento": documento,
        })

    saldo_actual = None
    if producto_id is not None and ubicacion_id is not None:
        saldo_actual = int(db.scalar(
            select(func.coalesce(func.sum(M.cantidad), 0)).where(M.producto_id == producto_id, M.ubicacion_id == ubicacion_id)
        ))
    return {"items": items, "total": total, "limit": limit, "offset": offset, "saldo_actual": saldo_actual}
