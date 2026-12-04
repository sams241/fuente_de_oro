"""Pedidos: la solicitud comercial de una tienda. Crear un pedido NO mueve inventario (eso lo hacen las entregas).

Estados: ABIERTO -> CERRADO (a mano, cuando el administrador lo da por cumplido) o ABIERTO -> CANCELADO
(solo si todavía no tiene entregas). Un pedido cerrado puede reabrirse; uno cancelado no.
"""
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.errors import AppError
from app.models import DetalleEntrega, DetallePedido, Entrega, Pedido, Tienda
from app.schemas.pedido import (
    DetallePedidoOut, EntregaDePedido, PedidoCrear, PedidoOut, TiendaResumen,
)
from app.services.validaciones import productos_activos
from app.tiempo import hoy_colombia

_CENTAVOS = Decimal("0.01")


def _dinero(valor) -> Decimal:
    return Decimal(str(valor or 0)).quantize(_CENTAVOS)


# ---------- crear ----------

def crear(db: Session, datos: PedidoCrear) -> Pedido:
    tienda = db.get(Tienda, datos.tienda_id)
    if tienda is None:
        raise AppError(422, "invalid_store", "La tienda no existe.")
    if not tienda.activo:
        raise AppError(422, "invalid_store", "La tienda está inactiva.")
    productos = productos_activos(db, datos.lineas, verbo="pedir")

    try:
        pedido = Pedido(tienda=tienda, fecha=datos.fecha or hoy_colombia(), estado="ABIERTO",
                        observaciones=datos.observaciones)
        for linea in datos.lineas:
            pedido.detalles.append(DetallePedido(
                producto=productos[linea.producto_id],
                cantidad_solicitada=linea.cantidad_bolsas,
                precio_acordado=linea.precio_acordado,
            ))
        db.add(pedido)
        db.commit()  # no hay movimientos de inventario: solo pedido y líneas
    except Exception:
        db.rollback()
        raise
    return pedido


# ---------- consultar ----------

def obtener(db: Session, pedido_id: int) -> Pedido:
    pedido = db.scalar(
        select(Pedido).where(Pedido.id == pedido_id)
        .options(selectinload(Pedido.detalles).selectinload(DetallePedido.producto), selectinload(Pedido.tienda))
    )
    if pedido is None:
        raise AppError(404, "order_not_found", "El pedido no existe.")
    return pedido


def detalles_out(db: Session, pedido: Pedido) -> list[DetallePedidoOut]:
    """Líneas del pedido con lo entregado hasta ahora (suma de todas sus entregas) y lo pendiente."""
    filas = db.execute(
        select(
            DetalleEntrega.detalle_pedido_id,
            func.sum(DetalleEntrega.cantidad_entregada),
            func.sum(DetalleEntrega.cantidad_entregada * DetalleEntrega.precio_venta_unitario),
        )
        .join(DetallePedido, DetallePedido.id == DetalleEntrega.detalle_pedido_id)
        .where(DetallePedido.pedido_id == pedido.id)
        .group_by(DetalleEntrega.detalle_pedido_id)
    ).all()
    entregado = {f[0]: (int(f[1]), _dinero(f[2])) for f in filas}
    resultado = []
    for d in pedido.detalles:
        cantidad, valor = entregado.get(d.id, (0, Decimal("0.00")))
        resultado.append(DetallePedidoOut(
            id=d.id, producto_id=d.producto_id, producto=d.producto.nombre,
            cantidad_solicitada=d.cantidad_solicitada, precio_acordado=d.precio_acordado,
            cantidad_entregada=cantidad, cantidad_pendiente=d.cantidad_solicitada - cantidad,
            valor_acordado=_dinero(d.cantidad_solicitada * Decimal(d.precio_acordado)), valor_entregado=valor,
        ))
    return resultado


def armar_salida(db: Session, pedido: Pedido) -> PedidoOut:
    detalles = detalles_out(db, pedido)
    entregas = db.execute(
        select(
            Entrega.id, Entrega.fecha, Entrega.recibido_por,
            func.sum(DetalleEntrega.cantidad_entregada),
            func.sum(DetalleEntrega.cantidad_entregada * DetalleEntrega.precio_venta_unitario),
        )
        .join(DetalleEntrega, DetalleEntrega.entrega_id == Entrega.id)
        .where(Entrega.pedido_id == pedido.id)
        .group_by(Entrega.id, Entrega.fecha, Entrega.recibido_por)
        .order_by(Entrega.fecha, Entrega.id)
    ).all()
    return PedidoOut(
        id=pedido.id,
        tienda=TiendaResumen(id=pedido.tienda.id, nombre=pedido.tienda.nombre),
        fecha=pedido.fecha, estado=pedido.estado, observaciones=pedido.observaciones, creado_en=pedido.creado_en,
        bolsas_solicitadas=sum(d.cantidad_solicitada for d in detalles),
        bolsas_entregadas=sum(d.cantidad_entregada for d in detalles),
        valor_acordado=sum((d.valor_acordado for d in detalles), Decimal("0.00")),
        valor_entregado=sum((d.valor_entregado for d in detalles), Decimal("0.00")),
        detalles=detalles,
        entregas=[EntregaDePedido(id=e[0], fecha=e[1], recibido_por=e[2], total_bolsas=int(e[3]), total_valor=_dinero(e[4]))
                  for e in entregas],
    )


def listar(db: Session, *, estado: str | None, tienda_id: int | None, desde: date | None, hasta: date | None,
           limit: int, offset: int):
    filtros = []
    if estado is not None:
        filtros.append(Pedido.estado == estado)
    if tienda_id is not None:
        filtros.append(Pedido.tienda_id == tienda_id)
    if desde is not None:
        filtros.append(Pedido.fecha >= desde)
    if hasta is not None:
        filtros.append(Pedido.fecha <= hasta)

    solicitado = (
        select(
            DetallePedido.pedido_id.label("pedido_id"),
            func.count(DetallePedido.id).label("lineas"),
            func.sum(DetallePedido.cantidad_solicitada).label("bolsas"),
            func.sum(DetallePedido.cantidad_solicitada * DetallePedido.precio_acordado).label("valor"),
        ).group_by(DetallePedido.pedido_id).subquery()
    )
    entregado = (
        select(DetallePedido.pedido_id.label("pedido_id"), func.sum(DetalleEntrega.cantidad_entregada).label("bolsas"))
        .join(DetalleEntrega, DetalleEntrega.detalle_pedido_id == DetallePedido.id)
        .group_by(DetallePedido.pedido_id).subquery()
    )
    total = db.scalar(select(func.count()).select_from(Pedido).where(*filtros))
    filas = db.execute(
        select(Pedido.id, Pedido.fecha, Pedido.estado, Pedido.tienda_id, Tienda.nombre,
               solicitado.c.lineas, solicitado.c.bolsas, solicitado.c.valor, entregado.c.bolsas)
        .join(Tienda, Tienda.id == Pedido.tienda_id)
        .join(solicitado, solicitado.c.pedido_id == Pedido.id)
        .outerjoin(entregado, entregado.c.pedido_id == Pedido.id)
        .where(*filtros)
        .order_by(Pedido.fecha.desc(), Pedido.id.desc())
        .limit(limit).offset(offset)
    ).all()
    items = []
    for f in filas:
        solicitadas, entregadas = int(f[6]), int(f[8] or 0)
        items.append({
            "id": f[0], "fecha": f[1], "estado": f[2], "tienda_id": f[3], "tienda": f[4], "lineas": int(f[5]),
            "bolsas_solicitadas": solicitadas, "bolsas_entregadas": entregadas,
            "bolsas_pendientes": solicitadas - entregadas, "valor_acordado": _dinero(f[7]),
        })
    return items, total


# ---------- cambios de estado ----------

def _exigir_abierto(pedido: Pedido) -> None:
    if pedido.estado != "ABIERTO":
        raise AppError(409, "order_not_open", f"El pedido está {pedido.estado.lower()}: solo se puede hacer con un pedido abierto.")


def _guardar(db: Session, pedido: Pedido, nuevo_estado: str) -> None:
    try:
        pedido.estado = nuevo_estado
        db.commit()
    except Exception:
        db.rollback()
        raise


def cancelar(db: Session, pedido_id: int) -> Pedido:
    pedido = obtener(db, pedido_id)
    _exigir_abierto(pedido)
    if db.scalar(select(func.count()).select_from(Entrega).where(Entrega.pedido_id == pedido.id)):
        raise AppError(409, "order_has_deliveries",
                       "Un pedido con entregas no se puede cancelar. Ciérralo si ya está cumplido.")
    _guardar(db, pedido, "CANCELADO")
    return pedido


def cerrar(db: Session, pedido_id: int) -> Pedido:
    pedido = obtener(db, pedido_id)
    _exigir_abierto(pedido)
    _guardar(db, pedido, "CERRADO")
    return pedido


def reabrir(db: Session, pedido_id: int) -> Pedido:
    pedido = obtener(db, pedido_id)
    if pedido.estado != "CERRADO":
        raise AppError(409, "order_not_closed", f"Solo se puede reabrir un pedido cerrado (este está {pedido.estado.lower()}).")
    _guardar(db, pedido, "ABIERTO")
    return pedido
