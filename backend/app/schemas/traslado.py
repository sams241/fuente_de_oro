from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.comunes import FechaHoraUTC
from app.tiempo import hoy_colombia


class _Entrada(BaseModel):
    # strip: quita espacios al inicio y al final. forbid: un campo mal escrito da error en vez de ignorarse.
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class LineaTraslado(_Entrada):
    producto_id: int = Field(gt=0)
    cantidad_bolsas: int = Field(gt=0, le=1_000_000)


class TrasladoCrear(_Entrada):
    fecha: date | None = None  # si se omite: hoy en Colombia
    # Si se omiten: origen = Bodega y destino = Camión (el caso normal: cargar el camión).
    ubicacion_origen_id: int | None = Field(default=None, gt=0)
    ubicacion_destino_id: int | None = Field(default=None, gt=0)
    observaciones: str | None = Field(default=None, max_length=500)
    # Si el traslado deja saldo negativo en el origen, la API avisa (409) y no lo registra
    # hasta que el cliente lo reenvíe con esto en true.
    confirmar_saldo_negativo: bool = False
    lineas: list[LineaTraslado] = Field(min_length=1, max_length=50)

    @field_validator("observaciones")
    @classmethod
    def _vacio_es_nulo(cls, valor: str | None) -> str | None:
        return valor or None

    @field_validator("fecha")
    @classmethod
    def _no_futura(cls, valor: date | None) -> date | None:
        if valor is not None and valor > hoy_colombia():
            raise ValueError("La fecha del traslado no puede ser futura")
        return valor

    @model_validator(mode="after")
    def _validar(self):
        vistos: set[int] = set()
        repetidos = sorted({l.producto_id for l in self.lineas if l.producto_id in vistos or vistos.add(l.producto_id)})
        if repetidos:
            raise ValueError(f"Hay productos repetidos en el traslado (ids {repetidos}): junta las cantidades en una sola línea")
        if self.ubicacion_origen_id is not None and self.ubicacion_origen_id == self.ubicacion_destino_id:
            raise ValueError("El origen y el destino no pueden ser la misma ubicación")
        return self


class UbicacionResumen(BaseModel):
    id: int
    nombre: str


class AdvertenciaSaldo(BaseModel):
    """Una línea que deja (o dejaría) saldo negativo en la ubicación de origen."""

    linea: int
    producto_id: int
    producto: str
    disponible: int
    solicitado: int
    saldo_resultante: int


class DetalleTrasladoOut(BaseModel):
    id: int
    producto_id: int
    producto: str
    cantidad_bolsas: int


class TrasladoOut(BaseModel):
    id: int
    fecha: date
    origen: UbicacionResumen
    destino: UbicacionResumen
    observaciones: str | None
    creado_en: FechaHoraUTC
    total_bolsas: int
    detalles: list[DetalleTrasladoOut]
    advertencias: list[AdvertenciaSaldo] = []  # solo si se confirmó un saldo negativo

    @classmethod
    def desde_orm(cls, traslado, advertencias=()) -> "TrasladoOut":
        detalles = [
            DetalleTrasladoOut(id=d.id, producto_id=d.producto_id, producto=d.producto.nombre, cantidad_bolsas=d.cantidad)
            for d in traslado.detalles
        ]
        return cls(
            id=traslado.id,
            fecha=traslado.fecha,
            origen=UbicacionResumen(id=traslado.origen.id, nombre=traslado.origen.nombre),
            destino=UbicacionResumen(id=traslado.destino.id, nombre=traslado.destino.nombre),
            observaciones=traslado.observaciones,
            creado_en=traslado.creado_en,
            total_bolsas=sum(d.cantidad_bolsas for d in detalles),
            detalles=detalles,
            advertencias=[AdvertenciaSaldo(**a) for a in advertencias],
        )


class TrasladoResumenOut(BaseModel):
    """Fila del listado: sin las líneas, solo totales."""

    id: int
    fecha: date
    origen: str
    destino: str
    lineas: int
    total_bolsas: int
