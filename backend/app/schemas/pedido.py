from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.comunes import Dinero, FechaHoraUTC
from app.tiempo import hoy_colombia

EstadoPedido = Literal["ABIERTO", "CERRADO", "CANCELADO"]


class _Entrada(BaseModel):
    # strip: quita espacios al inicio y al final. forbid: un campo mal escrito da error en vez de ignorarse.
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class LineaPedido(_Entrada):
    producto_id: int = Field(gt=0)
    cantidad_bolsas: int = Field(gt=0, le=1_000_000)
    precio_acordado: Dinero = Field(gt=0, max_digits=12, decimal_places=2)  # pesos por bolsa


class PedidoCrear(_Entrada):
    tienda_id: int = Field(gt=0)
    fecha: date | None = None  # si se omite: hoy en Colombia
    observaciones: str | None = Field(default=None, max_length=500)
    lineas: list[LineaPedido] = Field(min_length=1, max_length=50)

    @field_validator("observaciones")
    @classmethod
    def _vacio_es_nulo(cls, valor: str | None) -> str | None:
        return valor or None

    @field_validator("fecha")
    @classmethod
    def _no_futura(cls, valor: date | None) -> date | None:
        if valor is not None and valor > hoy_colombia():
            raise ValueError("La fecha del pedido no puede ser futura")
        return valor

    @model_validator(mode="after")
    def _sin_productos_repetidos(self):
        vistos: set[int] = set()
        repetidos = sorted({l.producto_id for l in self.lineas if l.producto_id in vistos or vistos.add(l.producto_id)})
        if repetidos:
            raise ValueError(f"Hay productos repetidos en el pedido (ids {repetidos}): junta las cantidades en una sola línea")
        return self


class TiendaResumen(BaseModel):
    id: int
    nombre: str


class DetallePedidoOut(BaseModel):
    id: int
    producto_id: int
    producto: str
    cantidad_solicitada: int
    precio_acordado: Dinero
    cantidad_entregada: int
    cantidad_pendiente: int  # negativa = se entregó de más
    valor_acordado: Dinero   # solicitada x precio acordado
    valor_entregado: Dinero  # lo realmente vendido: suma de entregada x precio real de cada entrega


class EntregaDePedido(BaseModel):
    id: int
    fecha: date
    recibido_por: str | None
    total_bolsas: int
    total_valor: Dinero


class PedidoOut(BaseModel):
    id: int
    tienda: TiendaResumen
    fecha: date
    estado: EstadoPedido
    observaciones: str | None
    creado_en: FechaHoraUTC
    bolsas_solicitadas: int
    bolsas_entregadas: int
    valor_acordado: Dinero
    valor_entregado: Dinero
    detalles: list[DetallePedidoOut]
    entregas: list[EntregaDePedido]


class PedidoResumenOut(BaseModel):
    """Fila del listado: sin las líneas, solo totales."""

    id: int
    fecha: date
    estado: EstadoPedido
    tienda_id: int
    tienda: str
    lineas: int
    bolsas_solicitadas: int
    bolsas_entregadas: int
    bolsas_pendientes: int  # puede ser negativa si se entregó de más
    valor_acordado: Dinero
