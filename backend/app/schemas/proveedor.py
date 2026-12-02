from pydantic import BaseModel, ConfigDict, Field

from app.schemas.comunes import ActualizacionParcial, EntradaBase


class ProveedorCrear(EntradaBase):
    nombre: str = Field(min_length=1, max_length=120)
    telefono: str | None = Field(default=None, max_length=30)
    direccion: str | None = Field(default=None, max_length=255)


class ProveedorActualizar(ActualizacionParcial):
    nombre: str | None = Field(default=None, min_length=1, max_length=120)
    telefono: str | None = Field(default=None, max_length=30)    # null lo borra
    direccion: str | None = Field(default=None, max_length=255)  # null la borra
    activo: bool | None = None


class ProveedorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    telefono: str | None
    direccion: str | None
    activo: bool
