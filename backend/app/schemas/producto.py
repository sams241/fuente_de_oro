from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class _ProductoEntrada(BaseModel):
    # strip: quita espacios al inicio y al final. forbid: un campo mal escrito da error en vez de ignorarse.
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    @field_validator("descripcion", check_fields=False)
    @classmethod
    def _descripcion_vacia_es_nula(cls, valor: str | None) -> str | None:
        return valor or None


class ProductoCrear(_ProductoEntrada):
    nombre: str = Field(min_length=1, max_length=50)
    descripcion: str | None = Field(default=None, max_length=255)


class ProductoActualizar(_ProductoEntrada):
    """Actualización parcial: solo se modifican los campos enviados."""

    nombre: str | None = Field(default=None, min_length=1, max_length=50)
    descripcion: str | None = Field(default=None, max_length=255)  # null borra la descripción
    activo: bool | None = None

    @model_validator(mode="after")
    def _validar_campos(self):
        if not self.model_fields_set:
            raise ValueError("Envía al menos un campo para actualizar")
        for obligatorio in ("nombre", "activo"):
            if obligatorio in self.model_fields_set and getattr(self, obligatorio) is None:
                raise ValueError(f"{obligatorio} no puede ser nulo")
        return self


class ProductoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    descripcion: str | None
    activo: bool
