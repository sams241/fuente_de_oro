import pytest
from sqlalchemy.exc import OperationalError

from app.database import get_db


def test_health_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_health_db_con_mysql_real(client):
    r = client.get("/health/db")
    if r.status_code == 503:
        pytest.skip("MySQL no disponible o sin migrar: revisa .env y las migraciones")
    assert r.status_code == 200
    assert r.json()["base_de_datos"] == "conectada"
    assert r.json()["ultima_migracion"] is not None


def test_health_db_caida_devuelve_503(app, client):
    class SesionCaida:
        def execute(self, *args, **kwargs):
            raise OperationalError("SELECT 1", {}, Exception("conexión rechazada"))

        def close(self):
            pass

    app.dependency_overrides[get_db] = lambda: SesionCaida()
    r = client.get("/health/db")
    assert r.status_code == 503
    assert r.json()["error"]["code"] == "db_unavailable"
    assert "conexión rechazada" not in r.text


def test_ruta_inexistente_usa_formato_uniforme(client):
    r = client.get("/no-existe")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "http_404"


def test_error_de_validacion_usa_formato_uniforme(app, client):
    @app.get("/_prueba/numero")
    def numero(n: int):
        return {"n": n}

    r = client.get("/_prueba/numero", params={"n": "abc"})
    assert r.status_code == 422
    body = r.json()["error"]
    assert body["code"] == "validation_error"
    assert body["details"][0]["campo"] == "query.n"


def test_error_inesperado_no_filtra_detalles(app, client):
    @app.get("/_prueba/falla")
    def falla():
        raise RuntimeError("detalle-secreto-interno")

    r = client.get("/_prueba/falla")
    assert r.status_code == 500
    assert r.json()["error"]["code"] == "internal_error"
    assert "detalle-secreto-interno" not in r.text


def test_health_db_avisa_si_faltan_migraciones(app, client):
    class Resultado:
        def __init__(self, valor):
            self.valor = valor

        def scalar(self):
            return self.valor

    class SesionDesactualizada:
        def execute(self, consulta, *args, **kwargs):
            return Resultado("006" if "MAX" in str(consulta) else 1)

        def close(self):
            pass

    app.dependency_overrides[get_db] = lambda: SesionDesactualizada()
    r = client.get("/health/db")
    assert r.status_code == 503
    error = r.json()["error"]
    assert error["code"] == "db_outdated" and "007" in error["message"] and "006" in error["message"]
