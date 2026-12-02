"""CRUD de productos. Todas las rutas exigen sesión iniciada.

No existe DELETE a propósito: los productos tienen historial (compras, pedidos, movimientos),
así que se desactivan con PATCH {"activo": false}.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.schemas.comunes import Pagina
from app.schemas.producto import ProductoActualizar, ProductoCrear, ProductoOut
from app.services import productos

router = APIRouter(
    prefix="/api/v1/productos",
    tags=["productos"],
    dependencies=[Depends(get_current_user)],  # protege TODAS las rutas de este router
)


@router.get("", response_model=Pagina[ProductoOut], summary="Listar productos")
def listar_productos(
    activo: bool | None = Query(None, description="true = solo activos, false = solo inactivos"),
    q: str | None = Query(None, max_length=50, description="texto contenido en el nombre"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    items, total = productos.listar(db, activo=activo, q=q, limit=limit, offset=offset)
    return Pagina[ProductoOut](
        items=[ProductoOut.model_validate(p) for p in items], total=total, limit=limit, offset=offset
    )


@router.post("", response_model=ProductoOut, status_code=201, summary="Crear un producto")
def crear_producto(datos: ProductoCrear, db: Session = Depends(get_db)):
    return productos.crear(db, nombre=datos.nombre, descripcion=datos.descripcion)


@router.get("/{producto_id}", response_model=ProductoOut, summary="Consultar un producto")
def obtener_producto(producto_id: int, db: Session = Depends(get_db)):
    return productos.obtener(db, producto_id)


@router.patch("/{producto_id}", response_model=ProductoOut, summary="Actualizar o desactivar un producto")
def actualizar_producto(producto_id: int, datos: ProductoActualizar, db: Session = Depends(get_db)):
    return productos.actualizar(db, producto_id, datos.model_dump(exclude_unset=True))
