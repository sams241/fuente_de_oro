"""CRUD de tiendas (clientes). Todas las rutas exigen sesión iniciada. Sin DELETE: se desactivan."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.schemas.comunes import Pagina
from app.schemas.tienda import TiendaActualizar, TiendaCrear, TiendaOut
from app.services import tiendas

router = APIRouter(
    prefix="/api/v1/tiendas",
    tags=["tiendas"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=Pagina[TiendaOut], summary="Listar tiendas")
def listar_tiendas(
    activo: bool | None = Query(None, description="true = solo activas, false = solo inactivas"),
    q: str | None = Query(None, max_length=120, description="texto contenido en el nombre"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    items, total = tiendas.listar(db, activo=activo, q=q, limit=limit, offset=offset)
    return Pagina[TiendaOut](
        items=[TiendaOut.model_validate(t) for t in items], total=total, limit=limit, offset=offset
    )


@router.post("", response_model=TiendaOut, status_code=201, summary="Crear una tienda")
def crear_tienda(datos: TiendaCrear, db: Session = Depends(get_db)):
    return tiendas.crear(
        db, nombre=datos.nombre, contacto=datos.contacto, telefono=datos.telefono, direccion=datos.direccion
    )


@router.get("/{tienda_id}", response_model=TiendaOut, summary="Consultar una tienda")
def obtener_tienda(tienda_id: int, db: Session = Depends(get_db)):
    return tiendas.obtener(db, tienda_id)


@router.patch("/{tienda_id}", response_model=TiendaOut, summary="Actualizar o desactivar una tienda")
def actualizar_tienda(tienda_id: int, datos: TiendaActualizar, db: Session = Depends(get_db)):
    return tiendas.actualizar(db, tienda_id, datos.model_dump(exclude_unset=True))
