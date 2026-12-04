"""Traslados entre ubicaciones (normalmente Bodega -> Camión). El total no cambia: solo la ubicación.

Registrar un traslado = crear el traslado, sus líneas Y dos movimientos por línea (salida del origen,
entrada al destino), todo en una sola transacción. Son inmutables, como el resto del libro de movimientos.

Regla de saldo: si una línea deja saldo negativo en el origen, NO se registra a menos que el cliente
confirme (confirmar_saldo_negativo=true); así la advertencia no se puede ignorar por accidente.
"""
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session, aliased, selectinload

from app.errors import AppError
from app.models import DetalleTraslado, MovimientoInventario, Traslado, Ubicacion
from app.schemas.traslado import TrasladoCrear
from app.services.inventario import saldos
from app.services.validaciones import productos_activos
from app.tiempo import hoy_colombia, momento_utc_para

ORIGEN_POR_DEFECTO = "Bodega"
DESTINO_POR_DEFECTO = "Camión"


def _ubicacion(db: Session, ubicacion_id: int | None, nombre_por_defecto: str, lado: str) -> Ubicacion:
    if ubicacion_id is None:
        ubicacion = db.scalar(select(Ubicacion).where(Ubicacion.nombre == nombre_por_defecto))
        if ubicacion is None:
            raise AppError(
                500, "location_missing",
                f"Falta la ubicación '{nombre_por_defecto}' en la base de datos. Carga seeds/01_datos_iniciales.sql.",
            )
        return ubicacion
    ubicacion = db.get(Ubicacion, ubicacion_id)
    if ubicacion is None:
        raise AppError(422, "invalid_location", f"La ubicación de {lado} no existe.")
    return ubicacion


def _advertencias(db: Session, origen: Ubicacion, datos: TrasladoCrear, productos) -> list[dict]:
    disponibles = saldos(db, origen.id, [l.producto_id for l in datos.lineas])
    avisos = []
    for numero, linea in enumerate(datos.lineas, start=1):
        disponible = disponibles[linea.producto_id]
        resultante = disponible - linea.cantidad_bolsas
        if resultante < 0:
            avisos.append({
                "linea": numero,
                "producto_id": linea.producto_id,
                "producto": productos[linea.producto_id].nombre,
                "disponible": disponible,
                "solicitado": linea.cantidad_bolsas,
                "saldo_resultante": resultante,
            })
    return avisos


def _crear_movimientos(db: Session, traslado: Traslado) -> None:
    """Por cada línea: una salida (negativa) en el origen y una entrada (positiva) en el destino."""
    momento = momento_utc_para(traslado.fecha)
    for detalle in traslado.detalles:
        db.add(MovimientoInventario(
            fecha_hora=momento, producto_id=detalle.producto_id, ubicacion_id=traslado.origen.id,
            cantidad=-detalle.cantidad, tipo="TRASLADO_SALIDA", detalle_traslado_id=detalle.id,
        ))
        db.add(MovimientoInventario(
            fecha_hora=momento, producto_id=detalle.producto_id, ubicacion_id=traslado.destino.id,
            cantidad=detalle.cantidad, tipo="TRASLADO_ENTRADA", detalle_traslado_id=detalle.id,
        ))


def registrar(db: Session, datos: TrasladoCrear) -> tuple[Traslado, list[dict]]:
    origen = _ubicacion(db, datos.ubicacion_origen_id, ORIGEN_POR_DEFECTO, "origen")
    destino = _ubicacion(db, datos.ubicacion_destino_id, DESTINO_POR_DEFECTO, "destino")
    if origen.id == destino.id:
        raise AppError(422, "invalid_location", "El origen y el destino no pueden ser la misma ubicación.")
    productos = productos_activos(db, datos.lineas, verbo="trasladar")

    avisos = _advertencias(db, origen, datos, productos)
    if avisos and not datos.confirmar_saldo_negativo:
        raise AppError(
            409, "insufficient_stock",
            f"El traslado dejaría saldo negativo en {origen.nombre}. "
            "Si es correcto, reenvía la solicitud con confirmar_saldo_negativo=true.",
            details=avisos,
        )

    try:
        traslado = Traslado(
            fecha=datos.fecha or hoy_colombia(), origen=origen, destino=destino, observaciones=datos.observaciones,
        )
        for linea in datos.lineas:
            traslado.detalles.append(DetalleTraslado(
                producto=productos[linea.producto_id], cantidad=linea.cantidad_bolsas,
            ))
        db.add(traslado)
        db.flush()  # asigna los ids del traslado y de sus líneas (aún sin confirmar)
        _crear_movimientos(db, traslado)
        db.commit()  # único commit: traslado + líneas + movimientos, o nada
    except Exception:
        db.rollback()
        raise
    return traslado, avisos


def obtener(db: Session, traslado_id: int) -> Traslado:
    traslado = db.scalar(
        select(Traslado)
        .where(Traslado.id == traslado_id)
        .options(
            selectinload(Traslado.detalles).selectinload(DetalleTraslado.producto),
            selectinload(Traslado.origen), selectinload(Traslado.destino),
        )
    )
    if traslado is None:
        raise AppError(404, "transfer_not_found", "El traslado no existe.")
    return traslado


def listar(db: Session, *, desde: date | None, hasta: date | None, limit: int, offset: int):
    filtros = []
    if desde is not None:
        filtros.append(Traslado.fecha >= desde)
    if hasta is not None:
        filtros.append(Traslado.fecha <= hasta)

    Origen, Destino = aliased(Ubicacion), aliased(Ubicacion)
    total = db.scalar(select(func.count()).select_from(Traslado).where(*filtros))
    filas = db.execute(
        select(
            Traslado.id, Traslado.fecha, Origen.nombre, Destino.nombre,
            func.count(DetalleTraslado.id), func.sum(DetalleTraslado.cantidad),
        )
        .join(Origen, Origen.id == Traslado.ubicacion_origen_id)
        .join(Destino, Destino.id == Traslado.ubicacion_destino_id)
        .join(DetalleTraslado, DetalleTraslado.traslado_id == Traslado.id)
        .where(*filtros)
        .group_by(Traslado.id, Traslado.fecha, Origen.nombre, Destino.nombre)
        .order_by(Traslado.fecha.desc(), Traslado.id.desc())
        .limit(limit).offset(offset)
    ).all()
    items = [
        {"id": f[0], "fecha": f[1], "origen": f[2], "destino": f[3], "lineas": int(f[4]), "total_bolsas": int(f[5])}
        for f in filas
    ]
    return items, total
