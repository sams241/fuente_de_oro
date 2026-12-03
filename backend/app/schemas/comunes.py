"""Esquemas y utilidades reutilizables por todos los módulos."""
import re
from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated, ClassVar, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, PlainSerializer, field_validator, model_validator

T = TypeVar("T")

# Dinero en pesos: entra como número o texto con 2 decimales y sale como número JSON (p. ej. 18000.5).
Dinero = Annotated[Decimal, PlainSerializer(lambda v: float(v), return_type=float, when_used="json")]

# La base guarda UTC sin zona; en la API sale con "Z" para que ningún cliente lo confunda con hora local.
FechaHoraUTC = Annotated[
    datetime,
    PlainSerializer(
        lambda d: d.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z"),
        return_type=str,
        when_used="json",
    ),
]


class Pagina(BaseModel, Generic[T]):
    """Respuesta estándar de los listados."""

    items: list[T]
    total: int    # total de filas que cumplen el filtro (sin contar la paginación)
    limit: int
    offset: int


_TELEFONO_PERMITIDO = re.compile(r"[0-9+()\- .]+")


def validar_telefono(valor: str | None) -> str | None:
    """Teléfonos colombianos y similares: números, espacios y + ( ) - .   Entre 7 y 15 dígitos."""
    if valor is None:
        return None
    if not _TELEFONO_PERMITIDO.fullmatch(valor):
        raise ValueError("El teléfono solo puede tener números, espacios y los signos + ( ) - .")
    if not 7 <= sum(c.isdigit() for c in valor) <= 15:
        raise ValueError("El teléfono debe tener entre 7 y 15 dígitos")
    return valor


class EntradaBase(BaseModel):
    """Base de los esquemas de entrada de contacto (proveedores, tiendas).

    strip: quita espacios al inicio y al final. forbid: un campo mal escrito da error en vez de ignorarse.
    """

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    @field_validator("telefono", "contacto", "direccion", check_fields=False)
    @classmethod
    def _vacio_es_nulo(cls, valor: str | None) -> str | None:
        return valor or None

    @field_validator("telefono", check_fields=False)
    @classmethod
    def _telefono_valido(cls, valor: str | None) -> str | None:
        return validar_telefono(valor)


class ActualizacionParcial(EntradaBase):
    """Base de los esquemas PATCH: solo se modifican los campos enviados."""

    campos_no_nulos: ClassVar[tuple[str, ...]] = ("nombre", "activo")

    @model_validator(mode="after")
    def _validar_campos(self):
        if not self.model_fields_set:
            raise ValueError("Envía al menos un campo para actualizar")
        for campo in self.campos_no_nulos:
            if campo in self.model_fields_set and getattr(self, campo) is None:
                raise ValueError(f"{campo} no puede ser nulo")
        return self
