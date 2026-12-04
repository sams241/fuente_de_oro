from datetime import date
from typing import Literal

from pydantic import BaseModel

from app.schemas.comunes import Dinero

AgruparVentas = Literal["dia", "mes", "producto", "tienda"]


class FilaVentas(BaseModel):
    id: int | None  # id del producto o de la tienda; nulo al agrupar por día o mes
    etiqueta: str   # nombre, o la fecha (AAAA-MM-DD) / mes (AAAA-MM)
    bolsas: int
    valor: Dinero
    precio_promedio: Dinero  # valor / bolsas


class VentasOut(BaseModel):
    desde: date
    hasta: date
    agrupar_por: AgruparVentas
    entregas: int
    total_bolsas: int
    total_valor: Dinero
    filas: list[FilaVentas]
