from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.comunes import Dinero, FechaHoraUTC
from app.tiempo import hoy_colombia

_CENTAVOS = Decimal("0.01")


class _Entrada(BaseModel):
    # strip: quita espacios al inicio y al final. forbid: un campo mal escrito da error en vez de ignorarse.
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class LineaCompra(_Entrada):
    producto_id: int = Field(gt=0)
    cantidad_bolsas: int = Field(gt=0, le=1_000_000)
    precio_compra_unitario: Dinero = Field(gt=0, max_digits=12, decimal_places=2)  # pesos por bolsa


class CompraCrear(_Entrada):
    proveedor_id: int = Field(gt=0)
    fecha: date | None = None  # si se omite: hoy en Colombia
    referencia: str | None = Field(default=None, max_length=60)        # p. ej. número de factura o remisión
    observaciones: str | None = Field(default=None, max_length=500)
    lineas: list[LineaCompra] = Field(min_length=1, max_length=50)

    @field_validator("referencia", "observaciones")
    @classmethod
    def _vacio_es_nulo(cls, valor: str | None) -> str | None:
        return valor or None

    @field_validator("fecha")
    @classmethod
    def _no_futura(cls, valor: date | None) -> date | None:
        if valor is not None and valor > hoy_colombia():
            raise ValueError("La fecha de la compra no puede ser futura")
        return valor

    @model_validator(mode="after")
    def _sin_productos_repetidos(self):
        vistos: set[int] = set()
        repetidos = sorted({l.producto_id for l in self.lineas if l.producto_id in vistos or vistos.add(l.producto_id)})
        if repetidos:
            raise ValueError(f"Hay productos repetidos en la compra (ids {repetidos}): junta las cantidades en una sola línea")
        return self


class ProveedorResumen(BaseModel):
    id: int
    nombre: str


class DetalleCompraOut(BaseModel):
    id: int
    producto_id: int
    producto: str
    cantidad_bolsas: int
    precio_compra_unitario: Dinero
    subtotal: Dinero


class CompraOut(BaseModel):
    id: int
    proveedor: ProveedorResumen
    fecha: date
    referencia: str | None
    observaciones: str | None
    creado_en: FechaHoraUTC
    total_bolsas: int
    total_valor: Dinero
    detalles: list[DetalleCompraOut]

    @classmethod
    def desde_orm(cls, compra) -> "CompraOut":
        detalles = [
            DetalleCompraOut(
                id=d.id,
                producto_id=d.producto_id,
                producto=d.producto.nombre,
                cantidad_bolsas=d.cantidad_bolsas,
                precio_compra_unitario=d.precio_compra_unitario,
                subtotal=(d.cantidad_bolsas * Decimal(d.precio_compra_unitario)).quantize(_CENTAVOS),
            )
            for d in compra.detalles
        ]
        return cls(
            id=compra.id,
            proveedor=ProveedorResumen(id=compra.proveedor.id, nombre=compra.proveedor.nombre),
            fecha=compra.fecha,
            referencia=compra.referencia,
            observaciones=compra.observaciones,
            creado_en=compra.creado_en,
            total_bolsas=sum(d.cantidad_bolsas for d in detalles),
            total_valor=sum((d.subtotal for d in detalles), Decimal("0.00")),
            detalles=detalles,
        )


class CompraResumenOut(BaseModel):
    """Fila del listado: sin las líneas, solo totales."""

    id: int
    fecha: date
    proveedor_id: int
    proveedor: str
    referencia: str | None
    lineas: int
    total_bolsas: int
    total_valor: Dinero
