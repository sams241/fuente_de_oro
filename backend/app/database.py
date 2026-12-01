"""Conexión a MySQL y sesión por petición.

Convención de transacciones: cada operación de negocio (compra, traslado, entrega) hace
db.commit() una sola vez al final. Si ocurre cualquier error antes, no se confirma nada:
al cerrar la sesión se deshace todo lo pendiente.
"""
from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings


@lru_cache
def get_engine() -> Engine:
    # El engine se crea al primer uso (no al importar), así el módulo se puede importar sin MySQL.
    return create_engine(
        get_settings().database_url,
        pool_pre_ping=True,   # detecta conexiones caídas antes de usarlas
        pool_recycle=1800,    # renueva conexiones cada 30 min
        connect_args={
            "init_command": "SET time_zone = '+00:00'",  # la sesión trabaja en UTC
            "connect_timeout": 5,
        },
    )


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """Dependencia de FastAPI: una sesión por petición, cerrada siempre al terminar."""
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()
