"""Entregas: despachar (total o parcialmente) un pedido desde el camión.

Registrar una entrega = crear la entrega, sus líneas Y una SALIDA_ENTREGA por línea en el Camión, todo en una
sola transacción. Son inmutables, como el resto del libro de movimientos.

Reglas:
- Solo sobre pedidos ABIERTOS. Se puede entregar más o menos de lo pedido (sin tope).
- Cada línea apunta a un producto del pedido y guarda el precio REAL de venta (por defecto, el acordado).
- Saldo negativo en el camión: se avisa (409) y no se registra hasta que el cliente confirme.
- Idempotencia: con una clave (cabecera Idempotency-Key), reenviar la misma entrega devuelve la ya registrada.
"""
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.errors import AppError
from app.models import DetalleEntrega, DetallePedido, Entrega, MovimientoInventario, Pedido, Tienda, Ubicacion
from app.schemas.entrega import DetalleEntregaOut, EntregaCrear, EntregaOut, PedidoDeEntrega
from app.schemas.pedido import TiendaResumen
from app.schemas.traslado import AdvertenciaSaldo
from app.services import pedidos
from app.services.inventario import advertencias_saldo
from app.tiempo import hoy_colombia, momento_utc_para

UBICACION_SALIDA = "Camión"  # las entregas siempre salen del camión
_CENTAVOS = Decimal("0.01")


def _dinero(valor) -> Decimal:
    return Decimal(str(valor or 0)).quantize(_CENTAVOS)


def _ubicacion_salida(db: Session) -> Ubicacion:
    ubicacion = db.scalar(select(Ubicacion).where(Ubicacion.nombre == UBICACION_SALIDA))
    if ubicacion is None:
        raise AppError(
            500, "location_missing",
            f"Falta la ubicación '{UBICACION_SALIDA}' en la base de datos. Carga seeds/01_datos_iniciales.sql.",
        )
    return ubicacion


def _crear_movimientos(db: Session, entrega: Entrega, ubicacion_id: int) -> None:
    """Una SALIDA_ENTREGA (negativa) por línea, en el camión, con la fecha de negocio de la entrega."""
    momento = momento_utc_para(entrega.fecha)
    for detalle in entrega.detalles:
        db.add(MovimientoInventario(
            fecha_hora=momento, producto_id=detalle.detalle_pedido.producto_id, ubicacion_id=ubicacion_id,
            cantidad=-detalle.cantidad_entregada, tipo="SALIDA_ENTREGA", detalle_entrega_id=detalle.id,
        ))


def _con_relaciones():
    return (
        selectinload(Entrega.detalles).selectinload(DetalleEntrega.detalle_pedido).selectinload(DetallePedido.producto),
        selectinload(Entrega.pedido).selectinload(Pedido.detalles).selectinload(DetallePedido.producto),
        selectinload(Entrega.pedido).selectinload(Pedido.tienda),
    )


def obtener(db: Session, entrega_id: int) -> Entrega:
    entrega = db.scalar(select(Entrega).where(Entrega.id == entrega_id).options(*_con_relaciones()))
    if entrega is None:
        raise AppError(404, "delivery_not_found", "La entrega no existe.")
    return entrega


def _por_clave(db: Session, clave: str | None) -> Entrega | None:
    if not clave:
        return None
    return db.scalar(select(Entrega).where(Entrega.clave_idempotencia == clave).options(*_con_relaciones()))


def _repeticion(previa: Entrega, datos: EntregaCrear) -> tuple[Entrega, list[dict], bool]:
    if previa.pedido_id != datos.pedido_id:
        raise AppError(409, "idempotency_key_reused",
                       "Esa clave de idempotencia ya se usó en una entrega de otro pedido. Genera una clave nueva.")
    return previa, [], True


def registrar(db: Session, datos: EntregaCrear, clave: str | None = None) -> tuple[Entrega, list[dict], bool]:
    """Devuelve (entrega, advertencias, repetida). repetida=True si la clave ya existía (no se creó nada nuevo)."""
    previa = _por_clave(db, clave)
    if previa is not None:
        return _repeticion(previa, datos)

    pedido = db.scalar(
        select(Pedido).where(Pedido.id == datos.pedido_id)
        .options(selectinload(Pedido.detalles).selectinload(DetallePedido.producto), selectinload(Pedido.tienda))
    )
    if pedido is None:
        raise AppError(422, "invalid_order", "El pedido no existe.")
    if pedido.estado != "ABIERTO":
        raise AppError(409, "order_not_open", f"El pedido está {pedido.estado.lower()}: no admite entregas.")

    del_pedido = {d.producto_id: d for d in pedido.detalles}
    problemas = [
        {"linea": n, "producto_id": l.producto_id, "mensaje": "El producto no está en el pedido."}
        for n, l in enumerate(datos.lineas, start=1) if l.producto_id not in del_pedido
    ]
    if problemas:
        raise AppError(422, "invalid_products", "Hay productos que no están en el pedido.", details=problemas)

    camion = _ubicacion_salida(db)
    avisos = advertencias_saldo(
        db, camion.id, [(l.producto_id, del_pedido[l.producto_id].producto.nombre, l.cantidad_bolsas) for l in datos.lineas]
    )
    if avisos and not datos.confirmar_saldo_negativo:
        raise AppError(
            409, "insufficient_stock",
            f"La entrega dejaría saldo negativo en {camion.nombre}. "
            "Si es correcto, reenvía la solicitud con confirmar_saldo_negativo=true.",
            details=avisos,
        )

    try:
        entrega = Entrega(
            pedido=pedido, fecha=datos.fecha or hoy_colombia(), recibido_por=datos.recibido_por,
            observaciones=datos.observaciones, clave_idempotencia=clave,
        )
        for linea in datos.lineas:
            detalle_pedido = del_pedido[linea.producto_id]
            entrega.detalles.append(DetalleEntrega(
                detalle_pedido=detalle_pedido,
                cantidad_entregada=linea.cantidad_bolsas,
                precio_venta_unitario=linea.precio_venta_unitario if linea.precio_venta_unitario is not None
                else detalle_pedido.precio_acordado,
            ))
        db.add(entrega)
        db.flush()  # asigna los ids de la entrega y de sus líneas (aún sin confirmar)
        _crear_movimientos(db, entrega, camion.id)
        db.commit()  # único commit: entrega + líneas + movimientos, o nada
    except IntegrityError:
        db.rollback()
        # Dos peticiones con la misma clave a la vez: la segunda choca con la restricción única.
        previa = _por_clave(db, clave)
        if previa is not None:
            return _repeticion(previa, datos)
        raise
    except Exception:
        db.rollback()
        raise
    return entrega, avisos, False


def armar_salida(db: Session, entrega: Entrega, advertencias=()) -> EntregaOut:
    pedido = entrega.pedido
    detalles = [
        DetalleEntregaOut(
            id=d.id, producto_id=d.detalle_pedido.producto_id, producto=d.detalle_pedido.producto.nombre,
            cantidad_bolsas=d.cantidad_entregada, precio_acordado=d.detalle_pedido.precio_acordado,
            precio_venta_unitario=d.precio_venta_unitario,
            subtotal=(d.cantidad_entregada * Decimal(d.precio_venta_unitario)).quantize(_CENTAVOS),
        )
        for d in entrega.detalles
    ]
    return EntregaOut(
        id=entrega.id,
        pedido=PedidoDeEntrega(
            id=pedido.id, estado=pedido.estado, tienda=TiendaResumen(id=pedido.tienda.id, nombre=pedido.tienda.nombre),
            detalles=pedidos.detalles_out(db, pedido),
        ),
        fecha=entrega.fecha, recibido_por=entrega.recibido_por, observaciones=entrega.observaciones,
        creado_en=entrega.creado_en,
        total_bolsas=sum(d.cantidad_bolsas for d in detalles),
        total_valor=sum((d.subtotal for d in detalles), Decimal("0.00")),
        detalles=detalles,
        advertencias=[AdvertenciaSaldo(**a) for a in advertencias],
    )


def listar(db: Session, *, pedido_id: int | None, tienda_id: int | None, desde: date | None, hasta: date | None,
           limit: int, offset: int):
    filtros = []
    if pedido_id is not None:
        filtros.append(Entrega.pedido_id == pedido_id)
    if tienda_id is not None:
        filtros.append(Pedido.tienda_id == tienda_id)
    if desde is not None:
        filtros.append(Entrega.fecha >= desde)
    if hasta is not None:
        filtros.append(Entrega.fecha <= hasta)

    total = db.scalar(select(func.count()).select_from(Entrega).join(Pedido, Pedido.id == Entrega.pedido_id).where(*filtros))
    filas = db.execute(
        select(
            Entrega.id, Entrega.fecha, Entrega.pedido_id, Pedido.tienda_id, Tienda.nombre,
            func.count(DetalleEntrega.id), func.sum(DetalleEntrega.cantidad_entregada),
            func.sum(DetalleEntrega.cantidad_entregada * DetalleEntrega.precio_venta_unitario),
        )
        .join(Pedido, Pedido.id == Entrega.pedido_id)
        .join(Tienda, Tienda.id == Pedido.tienda_id)
        .join(DetalleEntrega, DetalleEntrega.entrega_id == Entrega.id)
        .where(*filtros)
        .group_by(Entrega.id, Entrega.fecha, Entrega.pedido_id, Pedido.tienda_id, Tienda.nombre)
        .order_by(Entrega.fecha.desc(), Entrega.id.desc())
        .limit(limit).offset(offset)
    ).all()
    items = [
        {"id": f[0], "fecha": f[1], "pedido_id": f[2], "tienda_id": f[3], "tienda": f[4], "lineas": int(f[5]),
         "total_bolsas": int(f[6]), "total_valor": _dinero(f[7])}
        for f in filas
    ]
    return items, total
