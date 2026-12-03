"""Compras. Todas las rutas exigen sesión iniciada.

No hay PATCH ni DELETE: una compra registrada es un hecho histórico (ya movió inventario).
"""
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.errors import AppError
from app.schemas.compra import CompraCrear, CompraOut, CompraResumenOut
from app.schemas.comunes import Pagina
from app.services import compras

router = APIRouter(
    prefix="/api/v1/compras",
    tags=["compras"],
    dependencies=[Depends(get_current_user)],
)


@router.post("", response_model=CompraOut, status_code=201, summary="Registrar una compra (entra a Bodega)")
def registrar_compra(datos: CompraCrear, db: Session = Depends(get_db)):
    return CompraOut.desde_orm(compras.registrar(db, datos))


@router.get("", response_model=Pagina[CompraResumenOut], summary="Listar compras")
def listar_compras(
    proveedor_id: int | None = Query(None, gt=0),
    desde: date | None = Query(None, description="fecha de la compra, inclusive (AAAA-MM-DD)"),
    hasta: date | None = Query(None, description="fecha de la compra, inclusive (AAAA-MM-DD)"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    if desde and hasta and desde > hasta:
        raise AppError(422, "invalid_range", "'desde' no puede ser posterior a 'hasta'.")
    items, total = compras.listar(db, proveedor_id=proveedor_id, desde=desde, hasta=hasta, limit=limit, offset=offset)
    return Pagina[CompraResumenOut](
        items=[CompraResumenOut(**i) for i in items], total=total, limit=limit, offset=offset
    )


@router.get("/{compra_id}", response_model=CompraOut, summary="Consultar una compra con sus líneas")
def obtener_compra(compra_id: int, db: Session = Depends(get_db)):
    return CompraOut.desde_orm(compras.obtener(db, compra_id))
