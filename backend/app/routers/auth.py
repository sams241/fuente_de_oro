"""Inicio de sesión del administrador."""
import logging

from fastapi import APIRouter, Depends, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.dependencies import get_current_user
from app.errors import AppError
from app.models import Usuario
from app.schemas.auth import TokenOut, UsuarioOut
from app.security import (
    PASSWORD_MAX,
    create_access_token,
    dummy_hash,
    hash_password,
    needs_rehash,
    verify_password,
)

logger = logging.getLogger("fuente_de_oro")
router = APIRouter(prefix="/api/v1/auth", tags=["autenticación"])


@router.post("/login", response_model=TokenOut, summary="Iniciar sesión")
def login(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    limiter = request.app.state.login_limiter
    nombre = form.username.strip().lower()
    ip = request.client.host if request.client else "desconocida"
    clave = f"{ip}|{nombre}"

    # 1) ¿Está bloqueado? Se revisa antes de verificar nada, incluso con la contraseña correcta.
    espera = limiter.segundos_restantes(clave)
    if espera:
        raise AppError(
            429,
            "too_many_attempts",
            f"Demasiados intentos fallidos. Inténtalo de nuevo en {(espera + 59) // 60} minuto(s).",
            headers={"Retry-After": str(espera)},
        )

    # 2) Verificar. Si el usuario no existe se verifica contra un hash de relleno (mismo tiempo de respuesta).
    usuario = db.scalar(select(Usuario).where(Usuario.nombre_usuario == nombre))
    hash_guardado = usuario.password_hash if usuario else dummy_hash()
    clave_ok = len(form.password) <= PASSWORD_MAX and verify_password(hash_guardado, form.password)

    if not (clave_ok and usuario is not None and usuario.activo):
        limiter.registrar_fallo(clave)
        logger.warning("Login fallido usuario=%r ip=%s", nombre[:50], ip)
        # Mismo mensaje para usuario inexistente, inactivo o clave errónea: no revela cuál fue.
        raise AppError(
            401,
            "invalid_credentials",
            "Usuario o contraseña incorrectos.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    limiter.reiniciar(clave)
    if needs_rehash(usuario.password_hash):  # actualiza el hash si cambiaron los parámetros de argon2
        usuario.password_hash = hash_password(form.password)
        db.commit()

    token = create_access_token(usuario.id, usuario.password_hash, settings)
    return TokenOut(access_token=token, expires_in=settings.access_token_expire_minutes * 60)


@router.get("/me", response_model=UsuarioOut, summary="Usuario de la sesión actual")
def me(usuario: Usuario = Depends(get_current_user)):
    return usuario
