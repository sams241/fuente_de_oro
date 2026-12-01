"""Punto de entrada de la API.  Ejecutar desde la carpeta backend/:  uvicorn app.main:app --reload"""
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.errors import register_error_handlers
from app.routers import health


def create_app() -> FastAPI:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    settings = get_settings()
    production = settings.app_env == "production"

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="API REST del sistema de inventarios de Fuente de Oro.",
        # La documentación interactiva se desactiva en producción.
        docs_url=None if production else "/docs",
        redoc_url=None if production else "/redoc",
        openapi_url=None if production else "/openapi.json",
    )

    # CORS: solo los orígenes configurados, sin comodín.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    register_error_handlers(app)
    app.include_router(health.router)
    # Los módulos de negocio se montarán aquí bajo el prefijo /api/v1 (productos, compras, ...).
    return app


app = create_app()
