import os
import warnings

# Antes de importar la app: las pruebas usan SU PROPIO secreto, nunca el del .env.
os.environ["JWT_SECRET"] = "secreto-solo-para-pruebas-0123456789-abcdefghij"
if not os.path.exists(".env"):  # sin .env (p. ej. clon nuevo) las pruebas igual pueden importar la app
    os.environ.setdefault("DB_USER", "prueba")
    os.environ.setdefault("DB_PASSWORD", "prueba")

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
