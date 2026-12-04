"""Entregas (despachos desde el camión). Todas las rutas exigen sesión iniciada.

No hay PATCH ni DELETE: una entrega registrada ya movió inventario.

Idempotencia: el cliente (la pantalla del celular) debe generar un identificador único por INTENTO de entrega
y enviarlo en la cabecera `Idempotency-Key`. Si por mala señal o doble toque la petición llega dos veces, la
segunda devuelve la entrega ya registrada (200 + cabecera `Idempotent-Replayed: true`) en vez de duplicarla.
"""
import re
from datetime import date

from fastapi import APIRouter, Depends, Header, Query, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.errors import AppError
from app.schemas.comunes import Pagina
from app.schemas.entrega import EntregaCrear, EntregaOut, EntregaResumenOut
from app.services import entregas

router = APIRouter(
    prefix="/api/v1/entregas",
    tags=["entregas"],
    dependencies=[Depends(get_current_user)],
)

_CLAVE_VALIDA = re.compile(r"[A-Za-z0-9_-]{8,64}")


def _validar_clave(valor: str | None) -> str | None:
    if valor is None or not valor.strip():
        return None
    valor = valor.strip()
    if not _CLAVE_VALIDA.fullmatch(valor):
        raise AppError(422, "invalid_idempotency_key",
                       "Idempotency-Key debe tener de 8 a 64 caracteres: letras, números, guion o guion bajo (p. ej. un UUID).")
    return valor


@router.post("", response_model=EntregaOut, status_code=201, summary="Registrar una entrega (sale del Camión)")
def registrar_entrega(
    datos: EntregaCrear,
    response: Response,
    db: Session = Depends(get_db),
    idempotency_key: str | None = Header(None, alias="Idempotency-Key"),
):
    entrega, advertencias, repetida = entregas.registrar(db, datos, _validar_clave(idempotency_key))
    if repetida:
        response.status_code = 200
        response.headers["Idempotent-Replayed"] = "true"
    return entregas.armar_salida(db, entrega, advertencias)


@router.get("", response_model=Pagina[EntregaResumenOut], summary="Listar entregas")
def listar_entregas(
    pedido_id: int | None = Query(None, gt=0),
    tienda_id: int | None = Query(None, gt=0),
    desde: date | None = Query(None, description="fecha de la entrega, inclusive (AAAA-MM-DD)"),
    hasta: date | None = Query(None, description="fecha de la entrega, inclusive (AAAA-MM-DD)"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    if desde and hasta and desde > hasta:
        raise AppError(422, "invalid_range", "'desde' no puede ser posterior a 'hasta'.")
    items, total = entregas.listar(db, pedido_id=pedido_id, tienda_id=tienda_id, desde=desde, hasta=hasta, limit=limit, offset=offset)
    return Pagina[EntregaResumenOut](items=[EntregaResumenOut(**i) for i in items], total=total, limit=limit, offset=offset)


@router.get("/{entrega_id}", response_model=EntregaOut, summary="Consultar una entrega con sus líneas y lo que falta del pedido")
def obtener_entrega(entrega_id: int, db: Session = Depends(get_db)):
    return entregas.armar_salida(db, entregas.obtener(db, entrega_id))
