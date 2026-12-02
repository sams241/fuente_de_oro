"""CRUD de proveedores. Todas las rutas exigen sesión iniciada. Sin DELETE: se desactivan."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.schemas.comunes import Pagina
from app.schemas.proveedor import ProveedorActualizar, ProveedorCrear, ProveedorOut
from app.services import proveedores

router = APIRouter(
    prefix="/api/v1/proveedores",
    tags=["proveedores"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=Pagina[ProveedorOut], summary="Listar proveedores")
def listar_proveedores(
    activo: bool | None = Query(None, description="true = solo activos, false = solo inactivos"),
    q: str | None = Query(None, max_length=120, description="texto contenido en el nombre"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    items, total = proveedores.listar(db, activo=activo, q=q, limit=limit, offset=offset)
    return Pagina[ProveedorOut](
        items=[ProveedorOut.model_validate(p) for p in items], total=total, limit=limit, offset=offset
    )


@router.post("", response_model=ProveedorOut, status_code=201, summary="Crear un proveedor")
def crear_proveedor(datos: ProveedorCrear, db: Session = Depends(get_db)):
    return proveedores.crear(db, nombre=datos.nombre, telefono=datos.telefono, direccion=datos.direccion)


@router.get("/{proveedor_id}", response_model=ProveedorOut, summary="Consultar un proveedor")
def obtener_proveedor(proveedor_id: int, db: Session = Depends(get_db)):
    return proveedores.obtener(db, proveedor_id)


@router.patch("/{proveedor_id}", response_model=ProveedorOut, summary="Actualizar o desactivar un proveedor")
def actualizar_proveedor(proveedor_id: int, datos: ProveedorActualizar, db: Session = Depends(get_db)):
    return proveedores.actualizar(db, proveedor_id, datos.model_dump(exclude_unset=True))
