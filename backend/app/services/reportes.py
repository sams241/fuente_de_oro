"""Reportes de solo lectura. Ventas = lo ENTREGADO por el precio REAL de cada entrega (no lo pedido)."""
from collections import defaultdict
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import DetalleEntrega, DetallePedido, Entrega, Pedido, Producto, Tienda
from app.tiempo import hoy_colombia

_CENTAVOS = Decimal("0.01")


def _dinero(valor) -> Decimal:
    return Decimal(str(valor or 0)).quantize(_CENTAVOS)


def _fila(id_, etiqueta: str, bolsas: int, valor: Decimal) -> dict:
    promedio = (valor / bolsas).quantize(_CENTAVOS) if bolsas else Decimal("0.00")
    return {"id": id_, "etiqueta": etiqueta, "bolsas": bolsas, "valor": valor, "precio_promedio": promedio}


def ventas(db: Session, *, desde: date | None, hasta: date | None, agrupar_por: str,
           tienda_id: int | None, producto_id: int | None) -> dict:
    hasta = hasta or hoy_colombia()
    desde = desde or hasta.replace(day=1)  # por defecto: lo que va del mes
    if desde > hasta:
        raise AppError(422, "invalid_range", "'desde' no puede ser posterior a 'hasta'.")

    cantidad = DetalleEntrega.cantidad_entregada
    valor = DetalleEntrega.cantidad_entregada * DetalleEntrega.precio_venta_unitario
    filtros = [Entrega.fecha >= desde, Entrega.fecha <= hasta]
    if tienda_id is not None:
        filtros.append(Pedido.tienda_id == tienda_id)
    if producto_id is not None:
        filtros.append(DetallePedido.producto_id == producto_id)

    def base(*columnas):
        return (
            select(*columnas)
            .select_from(DetalleEntrega)
            .join(Entrega, Entrega.id == DetalleEntrega.entrega_id)
            .join(DetallePedido, DetallePedido.id == DetalleEntrega.detalle_pedido_id)
            .join(Pedido, Pedido.id == DetallePedido.pedido_id)
            .where(*filtros)
        )

    totales = db.execute(base(func.count(func.distinct(Entrega.id)), func.sum(cantidad), func.sum(valor))).one()
    entregas, total_bolsas, total_valor = int(totales[0]), int(totales[1] or 0), _dinero(totales[2])

    if agrupar_por == "producto":
        filas = db.execute(
            base(Producto.id, Producto.nombre, func.sum(cantidad), func.sum(valor))
            .join(Producto, Producto.id == DetallePedido.producto_id)
            .group_by(Producto.id, Producto.nombre)
        ).all()
        resultado = [_fila(f[0], f[1], int(f[2]), _dinero(f[3])) for f in filas]
        resultado.sort(key=lambda r: (-r["valor"], r["etiqueta"]))
    elif agrupar_por == "tienda":
        filas = db.execute(
            base(Tienda.id, Tienda.nombre, func.sum(cantidad), func.sum(valor))
            .join(Tienda, Tienda.id == Pedido.tienda_id)
            .group_by(Tienda.id, Tienda.nombre)
        ).all()
        resultado = [_fila(f[0], f[1], int(f[2]), _dinero(f[3])) for f in filas]
        resultado.sort(key=lambda r: (-r["valor"], r["etiqueta"]))
    else:  # dia o mes: se agrupa por día en SQL y el mes se arma en Python (igual en MySQL y SQLite)
        filas = db.execute(
            base(Entrega.fecha, func.sum(cantidad), func.sum(valor)).group_by(Entrega.fecha).order_by(Entrega.fecha)
        ).all()
        if agrupar_por == "dia":
            resultado = [_fila(None, f[0].isoformat(), int(f[1]), _dinero(f[2])) for f in filas]
        else:
            por_mes: dict[str, list] = defaultdict(lambda: [0, Decimal("0.00")])
            for f in filas:
                acumulado = por_mes[f[0].strftime("%Y-%m")]
                acumulado[0] += int(f[1])
                acumulado[1] += _dinero(f[2])
            resultado = [_fila(None, mes, b, v) for mes, (b, v) in sorted(por_mes.items())]

    return {"desde": desde, "hasta": hasta, "agrupar_por": agrupar_por, "entregas": entregas,
            "total_bolsas": total_bolsas, "total_valor": total_valor, "filas": resultado}
