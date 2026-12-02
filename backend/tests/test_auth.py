from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy import select

from app.config import get_settings
from app.models import Usuario
from app.security import hash_password
from tests.conftest import CLAVE_DE_PRUEBA, cabecera, iniciar_sesion

SECRETO = get_settings().jwt_secret.get_secret_value()


def _token_manual(user_id, secreto=SECRETO, algoritmo="HS256", exp_delta=timedelta(hours=1), pwf="x"):
    ahora = datetime.now(timezone.utc)
    payload = {"sub": str(user_id), "pwf": pwf, "iat": ahora, "exp": ahora + exp_delta}
    return jwt.encode(payload, None if algoritmo == "none" else secreto, algorithm=algoritmo)


# ---------- login ----------

def test_login_correcto_devuelve_token(auth_client, crear_usuario):
    user_id = crear_usuario()
    r = iniciar_sesion(auth_client)
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["token_type"] == "bearer"
    assert cuerpo["expires_in"] == get_settings().access_token_expire_minutes * 60
    assert jwt.decode(cuerpo["access_token"], SECRETO, algorithms=["HS256"])["sub"] == str(user_id)


def test_login_normaliza_mayusculas_y_espacios(auth_client, crear_usuario):
    crear_usuario()
    assert iniciar_sesion(auth_client, usuario="  ADMIN ").status_code == 200


def test_clave_incorrecta_y_usuario_inexistente_dan_el_mismo_error(auth_client, crear_usuario):
    crear_usuario()
    mala = iniciar_sesion(auth_client, password="otra-clave-incorrecta")
    fantasma = iniciar_sesion(auth_client, usuario="no-existe")
    assert mala.status_code == fantasma.status_code == 401
    assert mala.json() == fantasma.json()
    assert mala.json()["error"]["code"] == "invalid_credentials"
    assert mala.headers["www-authenticate"] == "Bearer"


def test_usuario_inactivo_no_puede_entrar(auth_client, crear_usuario):
    crear_usuario(activo=False)
    r = iniciar_sesion(auth_client)
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "invalid_credentials"


def test_password_enorme_se_rechaza_sin_romper(auth_client, crear_usuario):
    crear_usuario()
    assert iniciar_sesion(auth_client, password="a" * 5000).status_code == 401


def test_login_sin_campos_devuelve_422_uniforme(auth_client):
    r = auth_client.post("/api/v1/auth/login", data={"username": "admin"})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


def test_la_clave_no_se_guarda_en_claro(sesiones, crear_usuario):
    crear_usuario()
    with sesiones() as db:
        guardado = db.scalar(select(Usuario.password_hash))
    assert guardado.startswith("$argon2id$")
    assert CLAVE_DE_PRUEBA not in guardado


# ---------- bloqueo por intentos fallidos ----------

def test_se_bloquea_tras_cinco_fallos_y_se_libera_con_el_tiempo(auth_client, crear_usuario, reloj):
    crear_usuario()
    for _ in range(5):
        assert iniciar_sesion(auth_client, password="mala-clave-123").status_code == 401

    bloqueado = iniciar_sesion(auth_client, password="mala-clave-123")
    assert bloqueado.status_code == 429
    assert bloqueado.json()["error"]["code"] == "too_many_attempts"
    assert int(bloqueado.headers["retry-after"]) > 0

    # Durante el bloqueo ni la contraseña correcta entra.
    assert iniciar_sesion(auth_client).status_code == 429

    reloj.avanzar(get_settings().login_lock_minutes * 60 + 1)
    assert iniciar_sesion(auth_client).status_code == 200


def test_un_login_exitoso_reinicia_el_contador(auth_client, crear_usuario):
    crear_usuario()
    for _ in range(4):
        iniciar_sesion(auth_client, password="mala-clave-123")
    assert iniciar_sesion(auth_client).status_code == 200
    for _ in range(4):
        assert iniciar_sesion(auth_client, password="mala-clave-123").status_code == 401  # sin 429


def test_el_bloqueo_de_un_usuario_no_afecta_a_otro(auth_client, crear_usuario):
    crear_usuario("admin")
    crear_usuario("otro", password="otra-clave-segura-1")
    for _ in range(6):
        iniciar_sesion(auth_client, usuario="admin", password="mala-clave-123")
    assert iniciar_sesion(auth_client, usuario="admin").status_code == 429
    assert iniciar_sesion(auth_client, usuario="otro", password="otra-clave-segura-1").status_code == 200


# ---------- rutas protegidas (/me) ----------

def test_me_con_token_valido(auth_client, crear_usuario):
    crear_usuario()
    token = iniciar_sesion(auth_client).json()["access_token"]
    r = auth_client.get("/api/v1/auth/me", headers=cabecera(token))
    assert r.status_code == 200
    assert r.json()["nombre_usuario"] == "admin"
    assert "password_hash" not in r.text


def test_me_sin_token_da_401(auth_client):
    r = auth_client.get("/api/v1/auth/me")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "not_authenticated"
    assert r.headers["www-authenticate"] == "Bearer"


def test_me_con_token_basura_da_401(auth_client):
    r = auth_client.get("/api/v1/auth/me", headers=cabecera("esto-no-es-un-token"))
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "invalid_token"


def test_me_con_token_vencido_da_token_expired(auth_client, crear_usuario):
    user_id = crear_usuario()
    token = _token_manual(user_id, exp_delta=timedelta(seconds=-10))
    r = auth_client.get("/api/v1/auth/me", headers=cabecera(token))
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "token_expired"


def test_me_con_token_firmado_con_otro_secreto(auth_client, crear_usuario):
    user_id = crear_usuario()
    token = _token_manual(user_id, secreto="otro-secreto-distinto-de-32-caracteres-o-mas!!")
    assert auth_client.get("/api/v1/auth/me", headers=cabecera(token)).status_code == 401


def test_me_rechaza_token_con_algoritmo_none(auth_client, crear_usuario):
    user_id = crear_usuario()
    token = _token_manual(user_id, algoritmo="none")
    r = auth_client.get("/api/v1/auth/me", headers=cabecera(token))
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "invalid_token"


def test_token_deja_de_servir_si_cambia_la_contrasena(auth_client, crear_usuario, sesiones):
    crear_usuario()
    token = iniciar_sesion(auth_client).json()["access_token"]
    assert auth_client.get("/api/v1/auth/me", headers=cabecera(token)).status_code == 200
    with sesiones() as db:
        usuario = db.scalar(select(Usuario))
        usuario.password_hash = hash_password("contrasena-nueva-123")
        db.commit()
    assert auth_client.get("/api/v1/auth/me", headers=cabecera(token)).status_code == 401


def test_token_deja_de_servir_si_se_desactiva_el_usuario(auth_client, crear_usuario, sesiones):
    crear_usuario()
    token = iniciar_sesion(auth_client).json()["access_token"]
    with sesiones() as db:
        usuario = db.scalar(select(Usuario))
        usuario.activo = False
        db.commit()
    assert auth_client.get("/api/v1/auth/me", headers=cabecera(token)).status_code == 401


def test_token_de_usuario_inexistente_da_401(auth_client):
    token = _token_manual(user_id=999)
    assert auth_client.get("/api/v1/auth/me", headers=cabecera(token)).status_code == 401
