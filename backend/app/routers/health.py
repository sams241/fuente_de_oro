"""Chequeos de salud: /health (la API responde) y /health/db (MySQL responde y está migrado)."""
import logging

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.errors import AppError

logger = logging.getLogger("fuente_de_oro")
router = APIRouter(tags=["salud"])


@router.get("/health", summary="La API está en línea")
def health(settings: Settings = Depends(get_settings)):
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
        "entorno": settings.app_env,
    }


@router.get("/health/db", summary="La base de datos responde y está migrada")
def health_db(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        ultima = db.execute(text("SELECT MAX(version) FROM schema_migraciones")).scalar()
    except SQLAlchemyError:
        logger.exception("Falló el chequeo de la base de datos")
        raise AppError(
            503, "db_unavailable", "La base de datos no está disponible o no tiene las migraciones aplicadas."
        )
    return {"status": "ok", "base_de_datos": "conectada", "ultima_migracion": ultima}
