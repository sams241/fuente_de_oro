"""Pedidos. Todas las rutas exigen sesión iniciada.

Crear un pedido no mueve inventario. No se editan sus líneas: si algo está mal y no tiene entregas, se cancela
y se crea de nuevo. No hay DELETE.
"""
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.errors import AppError
from app.schemas.comunes import Pagina
from app.schemas.pedido import EstadoPedido, PedidoCrear, PedidoOut, PedidoResumenOut
from app.services import pedidos

router = APIRouter(
    prefix="/api/v1/pedidos",
    tags=["pedidos"],
    dependencies=[Depends(get_current_user)],
)


@router.post("", response_model=PedidoOut, status_code=201, summary="Crear un pedido (no mueve inventario)")
def crear_pedido(datos: PedidoCrear, db: Session = Depends(get_db)):
    return pedidos.armar_salida(db, pedidos.crear(db, datos))


@router.get("", response_model=Pagina[PedidoResumenOut], summary="Listar pedidos")
def listar_pedidos(
    estado: EstadoPedido | None = Query(None, description="ABIERTO, CERRADO o CANCELADO"),
    tienda_id: int | None = Query(None, gt=0),
    desde: date | None = Query(None, description="fecha del pedido, inclusive (AAAA-MM-DD)"),
    hasta: date | None = Query(None, description="fecha del pedido, inclusive (AAAA-MM-DD)"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    if desde and hasta and desde > hasta:
        raise AppError(422, "invalid_range", "'desde' no puede ser posterior a 'hasta'.")
    items, total = pedidos.listar(db, estado=estado, tienda_id=tienda_id, desde=desde, hasta=hasta, limit=limit, offset=offset)
    return Pagina[PedidoResumenOut](items=[PedidoResumenOut(**i) for i in items], total=total, limit=limit, offset=offset)


@router.get("/{pedido_id}", response_model=PedidoOut, summary="Consultar un pedido con sus líneas, entregas y pendientes")
def obtener_pedido(pedido_id: int, db: Session = Depends(get_db)):
    return pedidos.armar_salida(db, pedidos.obtener(db, pedido_id))


@router.post("/{pedido_id}/cancelar", response_model=PedidoOut, summary="Cancelar un pedido (solo si no tiene entregas)")
def cancelar_pedido(pedido_id: int, db: Session = Depends(get_db)):
    return pedidos.armar_salida(db, pedidos.cancelar(db, pedido_id))


@router.post("/{pedido_id}/cerrar", response_model=PedidoOut, summary="Cerrar un pedido (darlo por cumplido)")
def cerrar_pedido(pedido_id: int, db: Session = Depends(get_db)):
    return pedidos.armar_salida(db, pedidos.cerrar(db, pedido_id))


@router.post("/{pedido_id}/reabrir", response_model=PedidoOut, summary="Reabrir un pedido cerrado")
def reabrir_pedido(pedido_id: int, db: Session = Depends(get_db)):
    return pedidos.armar_salida(db, pedidos.reabrir(db, pedido_id))
