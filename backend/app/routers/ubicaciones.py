"""Ubicaciones (Bodega, Camión). Solo lectura: las dos del seed son todo lo que el negocio usa."""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Ubicacion
from app.schemas.ubicacion import UbicacionOut

router = APIRouter(
    prefix="/api/v1/ubicaciones",
    tags=["ubicaciones"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=list[UbicacionOut], summary="Listar ubicaciones")
def listar_ubicaciones(db: Session = Depends(get_db)):
    return db.scalars(select(Ubicacion).order_by(Ubicacion.id)).all()
