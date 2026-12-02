"""Dependencias compartidas de FastAPI."""
import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.errors import AppError
from app.models import Usuario
from app.security import decode_access_token, password_fingerprint

# auto_error=False: los errores los generamos nosotros, con el formato uniforme y en español.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)

_BEARER = {"WWW-Authenticate": "Bearer"}


def _no_autorizado(code: str, message: str) -> AppError:
    return AppError(401, code, message, headers=_BEARER)


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Usuario:
    """Exige un token válido y devuelve el usuario. Úsala en toda ruta protegida."""
    if not token:
        raise _no_autorizado("not_authenticated", "Debes iniciar sesión.")
    try:
        payload = decode_access_token(token, settings)
        user_id = int(payload["sub"])
    except jwt.ExpiredSignatureError:
        raise _no_autorizado("token_expired", "La sesión venció. Inicia sesión de nuevo.")
    except (jwt.InvalidTokenError, ValueError):
        raise _no_autorizado("invalid_token", "La sesión no es válida. Inicia sesión de nuevo.")

    usuario = db.get(Usuario, user_id)
    if (
        usuario is None
        or not usuario.activo
        or payload.get("pwf") != password_fingerprint(usuario.password_hash)
    ):
        raise _no_autorizado("invalid_token", "La sesión no es válida. Inicia sesión de nuevo.")
    return usuario
