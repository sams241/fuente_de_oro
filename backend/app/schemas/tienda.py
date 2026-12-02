from pydantic import BaseModel, ConfigDict, Field

from app.schemas.comunes import ActualizacionParcial, EntradaBase


class TiendaCrear(EntradaBase):
    nombre: str = Field(min_length=1, max_length=120)
    contacto: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=30)
    direccion: str | None = Field(default=None, max_length=255)


class TiendaActualizar(ActualizacionParcial):
    nombre: str | None = Field(default=None, min_length=1, max_length=120)
    contacto: str | None = Field(default=None, max_length=120)   # null lo borra
    telefono: str | None = Field(default=None, max_length=30)    # null lo borra
    direccion: str | None = Field(default=None, max_length=255)  # null la borra
    activo: bool | None = None


class TiendaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    contacto: str | None
    telefono: str | None
    direccion: str | None
    activo: bool
