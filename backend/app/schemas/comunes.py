"""Esquemas reutilizables por todos los módulos."""
from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class Pagina(BaseModel, Generic[T]):
    """Respuesta estándar de los listados."""

    items: list[T]
    total: int    # total de filas que cumplen el filtro (sin contar la paginación)
    limit: int
    offset: int
