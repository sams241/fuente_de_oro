"""Validaciones compartidas por los módulos que mueven inventario (compras, traslados, entregas)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import Producto


def productos_activos(db: Session, lineas, *, verbo: str) -> dict[int, Producto]:
    """Devuelve {producto_id: Producto} si TODOS existen y están activos.

    Si no, lanza 422 `invalid_products` con el detalle por línea (numeradas desde 1).
    `lineas`: cualquier lista de objetos con atributo `producto_id`. `verbo`: "comprar", "trasladar", ...
    """
    ids = [l.producto_id for l in lineas]
    encontrados = {p.id: p for p in db.scalars(select(Producto).where(Producto.id.in_(ids)))}
    problemas = []
    for numero, linea in enumerate(lineas, start=1):
        producto = encontrados.get(linea.producto_id)
        if producto is None:
            problemas.append({"linea": numero, "producto_id": linea.producto_id, "mensaje": "El producto no existe."})
        elif not producto.activo:
            problemas.append({"linea": numero, "producto_id": linea.producto_id, "mensaje": "El producto está inactivo."})
    if problemas:
        raise AppError(422, "invalid_products", f"Hay productos que no se pueden {verbo}.", details=problemas)
    return encontrados
