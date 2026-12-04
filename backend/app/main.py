"""Punto de entrada de la API.  Ejecutar desde la carpeta backend/:  uvicorn app.main:app --reload"""
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.errors import register_error_handlers
from app.rate_limit import LoginRateLimiter
from app.routers import (
    auth, compras, entregas, health, inventario, pedidos, productos, proveedores, reportes, tiendas, traslados, ubicaciones,
)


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
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
        expose_headers=["Idempotent-Replayed", "Retry-After"],  # para que el navegador pueda leerlas
    )

    app.state.login_limiter = LoginRateLimiter(
        max_fallos=settings.login_max_failures,
        bloqueo_segundos=settings.login_lock_minutes * 60,
    )

    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(productos.router)
    app.include_router(proveedores.router)
    app.include_router(tiendas.router)
    app.include_router(compras.router)
    app.include_router(traslados.router)
    app.include_router(ubicaciones.router)
    app.include_router(pedidos.router)
    app.include_router(entregas.router)
    app.include_router(inventario.router)
    app.include_router(reportes.router)
    # Módulos nuevos: mismo patrón, bajo /api/v1 y protegidos con Depends(get_current_user).
    return app


app = create_app()
