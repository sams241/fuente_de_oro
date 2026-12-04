"""Traslados entre ubicaciones. Todas las rutas exigen sesión iniciada.

No hay PATCH ni DELETE: un traslado registrado ya movió inventario.
"""
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.errors import AppError
from app.schemas.comunes import Pagina
from app.schemas.traslado import TrasladoCrear, TrasladoOut, TrasladoResumenOut
from app.services import traslados

router = APIRouter(
    prefix="/api/v1/traslados",
    tags=["traslados"],
    dependencies=[Depends(get_current_user)],
)


@router.post("", response_model=TrasladoOut, status_code=201, summary="Registrar un traslado (por defecto Bodega -> Camión)")
def registrar_traslado(datos: TrasladoCrear, db: Session = Depends(get_db)):
    traslado, advertencias = traslados.registrar(db, datos)
    return TrasladoOut.desde_orm(traslado, advertencias)


@router.get("", response_model=Pagina[TrasladoResumenOut], summary="Listar traslados")
def listar_traslados(
    desde: date | None = Query(None, description="fecha del traslado, inclusive (AAAA-MM-DD)"),
    hasta: date | None = Query(None, description="fecha del traslado, inclusive (AAAA-MM-DD)"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    if desde and hasta and desde > hasta:
        raise AppError(422, "invalid_range", "'desde' no puede ser posterior a 'hasta'.")
    items, total = traslados.listar(db, desde=desde, hasta=hasta, limit=limit, offset=offset)
    return Pagina[TrasladoResumenOut](
        items=[TrasladoResumenOut(**i) for i in items], total=total, limit=limit, offset=offset
    )


@router.get("/{traslado_id}", response_model=TrasladoOut, summary="Consultar un traslado con sus líneas")
def obtener_traslado(traslado_id: int, db: Session = Depends(get_db)):
    return TrasladoOut.desde_orm(traslados.obtener(db, traslado_id))
