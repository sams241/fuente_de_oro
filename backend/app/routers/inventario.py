"""Consulta de existencias y del historial de movimientos. Solo lectura; todas las rutas exigen sesión iniciada."""
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.schemas.inventario import ExistenciasOut, MovimientosOut, SaldoNegativo, TipoMovimiento
from app.services import inventario

router = APIRouter(
    prefix="/api/v1/inventario",
    tags=["inventario"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/existencias", response_model=ExistenciasOut, summary="Existencias por producto y ubicación")
def existencias(db: Session = Depends(get_db)):
    return inventario.existencias(db)


@router.get("/saldos-negativos", response_model=list[SaldoNegativo], summary="Saldos negativos por corregir")
def saldos_negativos(db: Session = Depends(get_db)):
    return inventario.saldos_negativos(db)


@router.get("/movimientos", response_model=MovimientosOut, summary="Historial de movimientos por producto y periodo")
def movimientos(
    producto_id: int | None = Query(None, gt=0),
    ubicacion_id: int | None = Query(None, gt=0),
    tipo: TipoMovimiento | None = Query(None),
    desde: date | None = Query(None, description="día de Colombia, inclusive (AAAA-MM-DD)"),
    hasta: date | None = Query(None, description="día de Colombia, inclusive (AAAA-MM-DD)"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    return inventario.movimientos(
        db, producto_id=producto_id, ubicacion_id=ubicacion_id, tipo=tipo, desde=desde, hasta=hasta,
        limit=limit, offset=offset,
    )
