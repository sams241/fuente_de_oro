from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.comunes import Dinero, FechaHoraUTC
from app.schemas.pedido import DetallePedidoOut, EstadoPedido, TiendaResumen
from app.schemas.traslado import AdvertenciaSaldo
from app.tiempo import hoy_colombia


class _Entrada(BaseModel):
    # strip: quita espacios al inicio y al final. forbid: un campo mal escrito da error en vez de ignorarse.
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class LineaEntrega(_Entrada):
    producto_id: int = Field(gt=0)  # debe ser un producto del pedido
    cantidad_bolsas: int = Field(gt=0, le=1_000_000)  # sin tope: se puede entregar más o menos de lo pedido
    # Precio REAL de venta por bolsa. Si se omite se usa el precio acordado en el pedido.
    precio_venta_unitario: Dinero | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)


class EntregaCrear(_Entrada):
    pedido_id: int = Field(gt=0)
    fecha: date | None = None  # si se omite: hoy en Colombia
    recibido_por: str | None = Field(default=None, max_length=120)
    observaciones: str | None = Field(default=None, max_length=500)
    # Si la entrega deja saldo negativo en el camión, la API avisa (409) y no la registra
    # hasta que el cliente la reenvíe con esto en true.
    confirmar_saldo_negativo: bool = False
    lineas: list[LineaEntrega] = Field(min_length=1, max_length=50)

    @field_validator("recibido_por", "observaciones")
    @classmethod
    def _vacio_es_nulo(cls, valor: str | None) -> str | None:
        return valor or None

    @field_validator("fecha")
    @classmethod
    def _no_futura(cls, valor: date | None) -> date | None:
        if valor is not None and valor > hoy_colombia():
            raise ValueError("La fecha de la entrega no puede ser futura")
        return valor

    @model_validator(mode="after")
    def _sin_productos_repetidos(self):
        vistos: set[int] = set()
        repetidos = sorted({l.producto_id for l in self.lineas if l.producto_id in vistos or vistos.add(l.producto_id)})
        if repetidos:
            raise ValueError(f"Hay productos repetidos en la entrega (ids {repetidos}): junta las cantidades en una sola línea")
        return self


class DetalleEntregaOut(BaseModel):
    id: int
    producto_id: int
    producto: str
    cantidad_bolsas: int
    precio_acordado: Dinero
    precio_venta_unitario: Dinero
    subtotal: Dinero  # cantidad x precio real de venta


class PedidoDeEntrega(BaseModel):
    """Estado del pedido DESPUÉS de esta entrega: qué falta por entregar."""

    id: int
    estado: EstadoPedido
    tienda: TiendaResumen
    detalles: list[DetallePedidoOut]


class EntregaOut(BaseModel):
    id: int
    pedido: PedidoDeEntrega
    fecha: date
    recibido_por: str | None
    observaciones: str | None
    creado_en: FechaHoraUTC
    total_bolsas: int
    total_valor: Dinero
    detalles: list[DetalleEntregaOut]
    advertencias: list[AdvertenciaSaldo] = []  # solo si se confirmó un saldo negativo


class EntregaResumenOut(BaseModel):
    """Fila del listado: sin las líneas, solo totales."""

    id: int
    fecha: date
    pedido_id: int
    tienda_id: int
    tienda: str
    lineas: int
    total_bolsas: int
    total_valor: Dinero
