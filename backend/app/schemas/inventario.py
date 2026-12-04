from datetime import date
from typing import Literal

from pydantic import BaseModel

from app.schemas.comunes import FechaHoraUTC

TipoMovimiento = Literal["ENTRADA_COMPRA", "SALIDA_ENTREGA", "TRASLADO_SALIDA", "TRASLADO_ENTRADA"]


class UbicacionSaldo(BaseModel):
    ubicacion_id: int
    ubicacion: str
    bolsas: int


class ExistenciaProducto(BaseModel):
    producto_id: int
    producto: str
    activo: bool
    por_ubicacion: list[UbicacionSaldo]
    total: int  # suma de todas las ubicaciones


class ExistenciasOut(BaseModel):
    items: list[ExistenciaProducto]
    totales_por_ubicacion: list[UbicacionSaldo]
    total_general: int


class SaldoNegativo(BaseModel):
    producto_id: int
    producto: str
    ubicacion_id: int
    ubicacion: str
    bolsas: int


class Documento(BaseModel):
    tipo: Literal["compra", "entrega", "traslado"]
    id: int


class MovimientoOut(BaseModel):
    id: int
    fecha_hora: FechaHoraUTC
    fecha: date  # el día en Colombia (UTC-5)
    tipo: TipoMovimiento
    producto_id: int
    producto: str
    ubicacion_id: int
    ubicacion: str
    cantidad: int  # entradas positivas, salidas negativas
    documento: Documento


class MovimientosOut(BaseModel):
    items: list[MovimientoOut]
    total: int
    limit: int
    offset: int
    # Solo si se filtró por producto Y ubicación: el saldo actual de esa pareja.
    saldo_actual: int | None = None
