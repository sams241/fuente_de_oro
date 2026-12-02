"""Manejo uniforme de errores. Toda respuesta de error tiene la forma:

    {"error": {"code": "...", "message": "...", "details": [...]}}   (details es opcional)

Los errores inesperados nunca muestran detalles internos al cliente; se registran en el log.
"""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("fuente_de_oro")


class AppError(Exception):
    """Error de negocio controlado. Los servicios lo lanzan con el código HTTP que corresponda."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: list | None = None,
        headers: dict[str, str] | None = None,
    ):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details
        self.headers = headers


def _response(
    status_code: int,
    code: str,
    message: str,
    details: list | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    error: dict = {"code": code, "message": message}
    if details:
        error["details"] = details
    return JSONResponse(status_code=status_code, content={"error": error}, headers=headers)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError):
        return _response(exc.status_code, exc.code, exc.message, exc.details, exc.headers)

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(_: Request, exc: StarletteHTTPException):
        return _response(exc.status_code, f"http_{exc.status_code}", str(exc.detail))

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_: Request, exc: RequestValidationError):
        details = [
            {"campo": ".".join(str(p) for p in err["loc"]), "mensaje": err["msg"], "tipo": err["type"]}
            for err in exc.errors()
        ]
        return _response(422, "validation_error", "Los datos enviados no son válidos.", details)

    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(_: Request, exc: IntegrityError):
        logger.warning("Violación de integridad: %s", exc.orig)
        return _response(409, "conflict", "La operación viola una regla de integridad de los datos.")

    @app.exception_handler(OperationalError)
    async def operational_error_handler(_: Request, exc: OperationalError):
        logger.error("Error operativo de base de datos: %s", exc.orig)
        return _response(503, "db_unavailable", "La base de datos no está disponible.")

    @app.exception_handler(Exception)
    async def unexpected_error_handler(_: Request, exc: Exception):
        logger.exception("Error inesperado")
        return _response(500, "internal_error", "Ocurrió un error interno. Inténtalo de nuevo.")
