import getpass

import pytest
from sqlalchemy import select

from app.models import Usuario
from scripts import crear_admin
from tests.conftest import cabecera, iniciar_sesion


@pytest.fixture
def ejecutar(monkeypatch, sesiones):
    """Ejecuta el script contra SQLite, simulando lo que el usuario teclea."""

    def _ejecutar(argv, *teclas):
        entradas = iter(teclas)
        monkeypatch.setattr(crear_admin, "get_session_factory", lambda: sesiones)
        monkeypatch.setattr(getpass, "getpass", lambda prompt="": next(entradas))
        return crear_admin.main(argv)

    return _ejecutar


def _usuarios(sesiones):
    with sesiones() as db:
        return list(db.scalars(select(Usuario)))


def test_crea_el_administrador_con_hash(ejecutar, sesiones, auth_client):
    assert ejecutar([], "una-clave-muy-segura", "una-clave-muy-segura") == 0
    [usuario] = _usuarios(sesiones)
    assert usuario.nombre_usuario == "admin" and usuario.activo
    assert usuario.password_hash.startswith("$argon2id$")
    assert iniciar_sesion(auth_client, password="una-clave-muy-segura").status_code == 200


def test_no_sobrescribe_un_usuario_existente(ejecutar, sesiones, crear_usuario):
    crear_usuario()
    hash_antes = _usuarios(sesiones)[0].password_hash
    assert ejecutar([], "otra-clave-muy-segura", "otra-clave-muy-segura") == 1
    assert _usuarios(sesiones)[0].password_hash == hash_antes


def test_restablecer_cambia_la_clave_e_invalida_sesiones(ejecutar, auth_client, crear_usuario):
    crear_usuario()
    token = iniciar_sesion(auth_client).json()["access_token"]
    assert auth_client.get("/api/v1/auth/me", headers=cabecera(token)).status_code == 200

    assert ejecutar(["--restablecer"], "clave-nueva-muy-segura", "clave-nueva-muy-segura") == 0

    assert auth_client.get("/api/v1/auth/me", headers=cabecera(token)).status_code == 401
    assert iniciar_sesion(auth_client).status_code == 401  # la clave vieja ya no sirve
    assert iniciar_sesion(auth_client, password="clave-nueva-muy-segura").status_code == 200


def test_restablecer_reactiva_un_usuario_inactivo(ejecutar, sesiones, crear_usuario):
    crear_usuario(activo=False)
    assert ejecutar(["--restablecer"], "clave-nueva-muy-segura", "clave-nueva-muy-segura") == 0
    assert _usuarios(sesiones)[0].activo is True


def test_restablecer_un_usuario_inexistente_falla(ejecutar, sesiones):
    assert ejecutar(["--restablecer"], "clave-nueva-muy-segura", "clave-nueva-muy-segura") == 1
    assert _usuarios(sesiones) == []


def test_rechaza_contrasena_corta(ejecutar, sesiones):
    assert ejecutar([], "corta") == 1
    assert _usuarios(sesiones) == []


def test_rechaza_contrasena_que_contiene_el_usuario(ejecutar, sesiones):
    assert ejecutar([], "mi-admin-123456") == 1
    assert _usuarios(sesiones) == []


def test_rechaza_si_las_claves_no_coinciden(ejecutar, sesiones):
    assert ejecutar([], "una-clave-muy-segura", "otra-clave-distinta") == 1
    assert _usuarios(sesiones) == []


def test_rechaza_un_nombre_de_usuario_invalido(ejecutar, sesiones):
    assert ejecutar(["--usuario", "Nombre Con Espacios"]) == 1
    assert _usuarios(sesiones) == []
