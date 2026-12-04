import os
import warnings

# Antes de importar la app: las pruebas usan SU PROPIO secreto, nunca el del .env.
os.environ["JWT_SECRET"] = "secreto-solo-para-pruebas-0123456789-abcdefghij"
if not os.path.exists(".env"):  # sin .env (p. ej. clon nuevo) las pruebas igual pueden importar la app
    os.environ.setdefault("DB_USER", "prueba")
    os.environ.setdefault("DB_PASSWORD", "prueba")

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import SAWarning
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import get_settings
from app.database import get_db
from app.main import create_app
from app.models import Base, Usuario
from app.rate_limit import LoginRateLimiter
from app.security import hash_password

CLAVE_DE_PRUEBA = "clave-segura-123"

# SQLite no tiene Decimal nativo (MySQL sí): el aviso es ruido en las pruebas.
warnings.filterwarnings("ignore", message=".*support Decimal objects natively.*", category=SAWarning)


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
def client(app):
    # raise_server_exceptions=False: los errores inesperados devuelven la respuesta 500 real.
    return TestClient(app, raise_server_exceptions=False)


class RelojFalso:
    """Reloj controlable para probar bloqueos sin esperar minutos reales."""

    def __init__(self):
        self.ahora = 1000.0

    def __call__(self) -> float:
        return self.ahora

    def avanzar(self, segundos: float) -> None:
        self.ahora += segundos


@pytest.fixture
def reloj():
    return RelojFalso()


@pytest.fixture
def sesiones():
    """Base SQLite en memoria: las pruebas de autenticación no tocan tu MySQL."""
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    engine.dispose()


@pytest.fixture
def auth_app(app, sesiones, reloj):
    def _get_db():
        db = sesiones()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _get_db
    s = get_settings()
    app.state.login_limiter = LoginRateLimiter(s.login_max_failures, s.login_lock_minutes * 60, reloj)
    return app


@pytest.fixture
def auth_client(auth_app):
    return TestClient(auth_app, raise_server_exceptions=False)


@pytest.fixture
def crear_usuario(sesiones):
    def _crear(nombre="admin", password=CLAVE_DE_PRUEBA, activo=True) -> int:
        with sesiones() as db:
            usuario = Usuario(nombre_usuario=nombre, password_hash=hash_password(password), activo=activo)
            db.add(usuario)
            db.commit()
            return usuario.id

    return _crear


def iniciar_sesion(client, usuario="admin", password=CLAVE_DE_PRUEBA):
    return client.post("/api/v1/auth/login", data={"username": usuario, "password": password})


def cabecera(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(auth_client, crear_usuario):
    """Crea el administrador, inicia sesión y devuelve la cabecera Authorization lista para usar."""
    crear_usuario()
    return cabecera(iniciar_sesion(auth_client).json()["access_token"])


class Negocio:
    """El negocio listo para probar: ubicaciones, 4 productos, un proveedor y 2 tiendas, más atajos para operar."""

    def __init__(self, client, headers, sesiones, productos, proveedor_id, tiendas, bodega, camion):
        self.c, self.h, self.sesiones = client, headers, sesiones
        self.productos, self.proveedor_id, self.tiendas = productos, proveedor_id, tiendas
        self.bodega, self.camion = bodega, camion

    def comprar(self, **cantidades):  # comprar(Primera=100) -> entra a Bodega a $1.000 por bolsa
        r = self.c.post("/api/v1/compras", headers=self.h, json={"proveedor_id": self.proveedor_id, "lineas": [
            {"producto_id": self.productos[n], "cantidad_bolsas": c, "precio_compra_unitario": 1000} for n, c in cantidades.items()]})
        assert r.status_code == 201, r.text
        return r.json()

    def trasladar(self, **cantidades):  # trasladar(Primera=50) -> Bodega a Camión
        r = self.c.post("/api/v1/traslados", headers=self.h, json={"lineas": [
            {"producto_id": self.productos[n], "cantidad_bolsas": c} for n, c in cantidades.items()]})
        assert r.status_code == 201, r.text
        return r.json()

    def cargar_camion(self):  # Bodega: Primera 100, Extra 60, Segunda 80; Camión: Primera 50, Extra 30
        self.comprar(Primera=100, Extra=60, Segunda=80)
        self.trasladar(Primera=50, Extra=30)

    def pedir(self, tienda="A", lineas=None, **extra):
        """lineas: {"Primera": (cantidad, precio_acordado)}. Devuelve la respuesta HTTP."""
        lineas = lineas if lineas is not None else {"Primera": (40, 20000)}
        cuerpo = {"tienda_id": self.tiendas[tienda], **extra, "lineas": [
            {"producto_id": self.productos[n], "cantidad_bolsas": c, "precio_acordado": p} for n, (c, p) in lineas.items()]}
        return self.c.post("/api/v1/pedidos", json=cuerpo, headers=self.h)

    def entregar(self, pedido_id, lineas, llave=None, **extra):
        """lineas: {"Primera": 30} o {"Primera": (30, precio_real)}. Devuelve la respuesta HTTP."""
        armadas = []
        for nombre, v in lineas.items():
            cantidad, precio = v if isinstance(v, tuple) else (v, None)
            linea = {"producto_id": self.productos[nombre], "cantidad_bolsas": cantidad}
            if precio is not None:
                linea["precio_venta_unitario"] = precio
            armadas.append(linea)
        cabeceras = {**self.h, **({"Idempotency-Key": llave} if llave else {})}
        return self.c.post("/api/v1/entregas", json={"pedido_id": pedido_id, **extra, "lineas": armadas}, headers=cabeceras)

    def saldo(self, producto, ubicacion):
        from sqlalchemy import func, select
        from app.models import MovimientoInventario
        with self.sesiones() as db:
            return int(db.scalar(select(func.coalesce(func.sum(MovimientoInventario.cantidad), 0)).where(
                MovimientoInventario.producto_id == self.productos[producto],
                MovimientoInventario.ubicacion_id == (self.bodega if ubicacion == "Bodega" else self.camion))))

    def contar(self):  # (entregas, líneas de entrega, movimientos)
        from sqlalchemy import func, select
        from app.models import DetalleEntrega, Entrega, MovimientoInventario
        with self.sesiones() as db:
            return tuple(db.scalar(select(func.count()).select_from(m)) for m in (Entrega, DetalleEntrega, MovimientoInventario))


@pytest.fixture
def negocio(auth_client, admin_headers, sesiones):
    from app.models import Ubicacion
    with sesiones() as db:
        db.add_all([Ubicacion(nombre="Bodega"), Ubicacion(nombre="Camión")])
        db.commit()
        ubic = {u.nombre: u.id for u in db.query(Ubicacion)}
    productos = {n: auth_client.post("/api/v1/productos", json={"nombre": n}, headers=admin_headers).json()["id"]
                 for n in ["Pica", "Segunda", "Primera", "Extra"]}
    proveedor_id = auth_client.post("/api/v1/proveedores", json={"nombre": "Proveedor A"}, headers=admin_headers).json()["id"]
    tiendas = {n: auth_client.post("/api/v1/tiendas", json={"nombre": f"Tienda {n}"}, headers=admin_headers).json()["id"] for n in "AB"}
    return Negocio(auth_client, admin_headers, sesiones, productos, proveedor_id, tiendas, ubic["Bodega"], ubic["Camión"])
