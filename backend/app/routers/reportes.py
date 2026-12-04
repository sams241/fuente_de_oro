"""Reportes. Solo lectura; todas las rutas exigen sesión iniciada."""
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.schemas.reportes import AgruparVentas, VentasOut
from app.services import reportes

router = APIRouter(
    prefix="/api/v1/reportes",
    tags=["reportes"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/ventas", response_model=VentasOut, summary="Ventas: lo entregado por el precio real de cada entrega")
def ventas(
    desde: date | None = Query(None, description="fecha de la entrega, inclusive; por defecto el día 1 del mes de 'hasta'"),
    hasta: date | None = Query(None, description="fecha de la entrega, inclusive; por defecto hoy en Colombia"),
    agrupar_por: AgruparVentas = Query("dia", description="dia, mes, producto o tienda"),
    tienda_id: int | None = Query(None, gt=0),
    producto_id: int | None = Query(None, gt=0),
    db: Session = Depends(get_db),
):
    return reportes.ventas(db, desde=desde, hasta=hasta, agrupar_por=agrupar_por, tienda_id=tienda_id, producto_id=producto_id)
