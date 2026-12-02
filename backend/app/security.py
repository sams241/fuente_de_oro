"""Contraseñas (argon2id) y tokens JWT."""
import hashlib
import re
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.config import Settings

_hasher = PasswordHasher()  # argon2id con parámetros por defecto seguros
_ALGORITMO = "HS256"

USUARIO_VALIDO = re.compile(r"[a-z0-9._-]{3,50}")
PASSWORD_MIN = 10
PASSWORD_MAX = 128


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)


@lru_cache
def dummy_hash() -> str:
    """Hash de relleno: se verifica cuando el usuario no existe, para no revelarlo por el tiempo de respuesta."""
    return _hasher.hash("contraseña-de-relleno-que-nadie-usa")


def validar_password(password: str, nombre_usuario: str) -> str | None:
    """Devuelve un mensaje de error si la contraseña no cumple la política, o None si es válida."""
    if len(password) < PASSWORD_MIN:
        return f"La contraseña debe tener al menos {PASSWORD_MIN} caracteres."
    if len(password) > PASSWORD_MAX:
        return f"La contraseña no puede superar {PASSWORD_MAX} caracteres."
    if nombre_usuario and nombre_usuario.lower() in password.lower():
        return "La contraseña no debe contener el nombre de usuario."
    return None


def password_fingerprint(password_hash: str) -> str:
    """Huella corta del hash. Va dentro del token: si la contraseña cambia, los tokens viejos dejan de servir."""
    return hashlib.sha256(password_hash.encode("utf-8")).hexdigest()[:16]


def create_access_token(user_id: int, password_hash: str, settings: Settings) -> str:
    ahora = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "pwf": password_fingerprint(password_hash),
        "iat": ahora,
        "exp": ahora + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret.get_secret_value(), algorithm=_ALGORITMO)


def decode_access_token(token: str, settings: Settings) -> dict:
    """Valida firma y expiración. Lanza jwt.ExpiredSignatureError o jwt.InvalidTokenError."""
    return jwt.decode(
        token,
        settings.jwt_secret.get_secret_value(),
        algorithms=[_ALGORITMO],  # lista explícita: evita aceptar algoritmos inseguros
        options={"require": ["exp", "sub"]},
    )
