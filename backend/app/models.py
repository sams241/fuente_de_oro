"""Modelos ORM. Solo DESCRIBEN tablas que ya crean las migraciones SQL (carpeta database/).

Nunca uses Base.metadata.create_all contra MySQL: el esquema se cambia únicamente con migraciones.
(Solo se usa create_all en las pruebas, contra SQLite en memoria.)
"""
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import BigInteger, Boolean, Date, DateTime, Enum, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


def _ahora_utc() -> datetime:
    # La base guarda DATETIME en UTC, sin zona horaria.
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Usuario(Base):
    __tablename__ = "usuario"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre_usuario: Mapped[str] = mapped_column(String(50), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=_ahora_utc)


class Producto(Base):
    __tablename__ = "producto"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(50), unique=True)
    descripcion: Mapped[str | None] = mapped_column(String(255), nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)


class Proveedor(Base):
    __tablename__ = "proveedor"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120))  # sin restricción de unicidad en la base
    telefono: Mapped[str | None] = mapped_column(String(30), nullable=True)
    direccion: Mapped[str | None] = mapped_column(String(255), nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)


class Tienda(Base):
    __tablename__ = "tienda"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120))  # sin restricción de unicidad en la base
    contacto: Mapped[str | None] = mapped_column(String(120), nullable=True)
    telefono: Mapped[str | None] = mapped_column(String(30), nullable=True)
    direccion: Mapped[str | None] = mapped_column(String(255), nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)


class Ubicacion(Base):
    __tablename__ = "ubicacion"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(50), unique=True)


class Compra(Base):
    __tablename__ = "compra"

    id: Mapped[int] = mapped_column(primary_key=True)
    proveedor_id: Mapped[int] = mapped_column(ForeignKey("proveedor.id"))
    fecha: Mapped[date] = mapped_column(Date)
    referencia: Mapped[str | None] = mapped_column(String(60), nullable=True)
    observaciones: Mapped[str | None] = mapped_column(String(500), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=_ahora_utc)

    proveedor: Mapped["Proveedor"] = relationship()
    detalles: Mapped[list["DetalleCompra"]] = relationship(
        back_populates="compra", order_by="DetalleCompra.id"
    )


class DetalleCompra(Base):
    __tablename__ = "detalle_compra"

    id: Mapped[int] = mapped_column(primary_key=True)
    compra_id: Mapped[int] = mapped_column(ForeignKey("compra.id"))
    producto_id: Mapped[int] = mapped_column(ForeignKey("producto.id"))
    cantidad_bolsas: Mapped[int] = mapped_column(Integer)
    precio_compra_unitario: Mapped[Decimal] = mapped_column(Numeric(12, 2))

    compra: Mapped["Compra"] = relationship(back_populates="detalles")
    producto: Mapped["Producto"] = relationship()


TIPOS_MOVIMIENTO = ("ENTRADA_COMPRA", "SALIDA_ENTREGA", "TRASLADO_SALIDA", "TRASLADO_ENTRADA")


class MovimientoInventario(Base):
    """Libro de movimientos: existencias = suma de `cantidad` por producto y ubicación.

    Nunca se edita ni se borra. Entradas positivas, salidas negativas.
    Cada movimiento apunta a exactamente una línea de origen (compra, entrega o traslado); la base lo
    garantiza con restricciones CHECK y claves únicas (migración 005).
    """

    __tablename__ = "movimiento_inventario"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime, default=_ahora_utc)
    producto_id: Mapped[int] = mapped_column(ForeignKey("producto.id"))
    ubicacion_id: Mapped[int] = mapped_column(ForeignKey("ubicacion.id"))
    cantidad: Mapped[int] = mapped_column(Integer)
    tipo: Mapped[str] = mapped_column(Enum(*TIPOS_MOVIMIENTO, name="tipo_movimiento"))
    detalle_compra_id: Mapped[int | None] = mapped_column(ForeignKey("detalle_compra.id"), nullable=True)
    detalle_entrega_id: Mapped[int | None] = mapped_column(ForeignKey("detalle_entrega.id"), nullable=True)
    detalle_traslado_id: Mapped[int | None] = mapped_column(ForeignKey("detalle_traslado.id"), nullable=True)


class Traslado(Base):
    __tablename__ = "traslado"

    id: Mapped[int] = mapped_column(primary_key=True)
    fecha: Mapped[date] = mapped_column(Date)
    ubicacion_origen_id: Mapped[int] = mapped_column(ForeignKey("ubicacion.id"))
    ubicacion_destino_id: Mapped[int] = mapped_column(ForeignKey("ubicacion.id"))
    observaciones: Mapped[str | None] = mapped_column(String(500), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=_ahora_utc)

    origen: Mapped["Ubicacion"] = relationship(foreign_keys=[ubicacion_origen_id])
    destino: Mapped["Ubicacion"] = relationship(foreign_keys=[ubicacion_destino_id])
    detalles: Mapped[list["DetalleTraslado"]] = relationship(
        back_populates="traslado", order_by="DetalleTraslado.id"
    )


class DetalleTraslado(Base):
    __tablename__ = "detalle_traslado"

    id: Mapped[int] = mapped_column(primary_key=True)
    traslado_id: Mapped[int] = mapped_column(ForeignKey("traslado.id"))
    producto_id: Mapped[int] = mapped_column(ForeignKey("producto.id"))
    cantidad: Mapped[int] = mapped_column(Integer)

    traslado: Mapped["Traslado"] = relationship(back_populates="detalles")
    producto: Mapped["Producto"] = relationship()


ESTADOS_PEDIDO = ("ABIERTO", "CERRADO", "CANCELADO")


class Pedido(Base):
    __tablename__ = "pedido"

    id: Mapped[int] = mapped_column(primary_key=True)
    tienda_id: Mapped[int] = mapped_column(ForeignKey("tienda.id"))
    fecha: Mapped[date] = mapped_column(Date)
    estado: Mapped[str] = mapped_column(Enum(*ESTADOS_PEDIDO, name="estado_pedido"), default="ABIERTO")
    observaciones: Mapped[str | None] = mapped_column(String(500), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=_ahora_utc)

    tienda: Mapped["Tienda"] = relationship()
    detalles: Mapped[list["DetallePedido"]] = relationship(back_populates="pedido", order_by="DetallePedido.id")


class DetallePedido(Base):
    __tablename__ = "detalle_pedido"

    id: Mapped[int] = mapped_column(primary_key=True)
    pedido_id: Mapped[int] = mapped_column(ForeignKey("pedido.id"))
    producto_id: Mapped[int] = mapped_column(ForeignKey("producto.id"))
    cantidad_solicitada: Mapped[int] = mapped_column(Integer)
    precio_acordado: Mapped[Decimal] = mapped_column(Numeric(12, 2))

    pedido: Mapped["Pedido"] = relationship(back_populates="detalles")
    producto: Mapped["Producto"] = relationship()


class Entrega(Base):
    __tablename__ = "entrega"

    id: Mapped[int] = mapped_column(primary_key=True)
    pedido_id: Mapped[int] = mapped_column(ForeignKey("pedido.id"))
    fecha: Mapped[date] = mapped_column(Date)
    recibido_por: Mapped[str | None] = mapped_column(String(120), nullable=True)
    observaciones: Mapped[str | None] = mapped_column(String(500), nullable=True)
    clave_idempotencia: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)  # migración 007
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=_ahora_utc)

    pedido: Mapped["Pedido"] = relationship()
    detalles: Mapped[list["DetalleEntrega"]] = relationship(back_populates="entrega", order_by="DetalleEntrega.id")


class DetalleEntrega(Base):
    __tablename__ = "detalle_entrega"

    id: Mapped[int] = mapped_column(primary_key=True)
    entrega_id: Mapped[int] = mapped_column(ForeignKey("entrega.id"))
    detalle_pedido_id: Mapped[int] = mapped_column(ForeignKey("detalle_pedido.id"))
    cantidad_entregada: Mapped[int] = mapped_column(Integer)
    precio_venta_unitario: Mapped[Decimal] = mapped_column(Numeric(12, 2))  # precio REAL de venta (base del reporte de ventas)

    entrega: Mapped["Entrega"] = relationship(back_populates="detalles")
    detalle_pedido: Mapped["DetallePedido"] = relationship()
