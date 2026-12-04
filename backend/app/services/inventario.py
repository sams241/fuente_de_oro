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
