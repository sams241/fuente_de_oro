"""Pruebas de proveedores y tiendas. Los casos comunes se ejecutan sobre los dos módulos."""
import pytest

MODULOS = {
    "proveedores": {"url": "/api/v1/proveedores", "extra": {}, "no_existe": "supplier_not_found"},
    "tiendas": {"url": "/api/v1/tiendas", "extra": {"contacto": "Doña Marta"}, "no_existe": "store_not_found"},
}


@pytest.fixture(params=list(MODULOS))
def modulo(request):
    return MODULOS[request.param]


def crear(client, headers, modulo, nombre="Alfa", **campos):
    return client.post(modulo["url"], json={"nombre": nombre, **campos}, headers=headers)


# ---------- protección ----------

@pytest.mark.parametrize("metodo,sufijo", [("get", ""), ("post", ""), ("get", "/1"), ("patch", "/1")])
def test_todas_las_rutas_exigen_sesion(auth_client, modulo, metodo, sufijo):
    r = getattr(auth_client, metodo)(modulo["url"] + sufijo)
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "not_authenticated"


def test_no_existe_delete(auth_client, admin_headers, modulo):
    crear(auth_client, admin_headers, modulo)
    assert auth_client.delete(f"{modulo['url']}/1", headers=admin_headers).status_code == 405


# ---------- crear ----------

def test_crear_con_todos_los_campos(auth_client, admin_headers, modulo):
    r = crear(auth_client, admin_headers, modulo, "Alfa", telefono="320 320 0581",
              direccion="Calle 1 # 2-3", **modulo["extra"])
    assert r.status_code == 201
    cuerpo = r.json()
    assert cuerpo["id"] == 1 and cuerpo["nombre"] == "Alfa" and cuerpo["activo"] is True
    assert cuerpo["telefono"] == "320 320 0581" and cuerpo["direccion"] == "Calle 1 # 2-3"
    for campo, valor in modulo["extra"].items():
        assert cuerpo[campo] == valor


def test_crear_solo_con_nombre(auth_client, admin_headers, modulo):
    r = crear(auth_client, admin_headers, modulo)
    assert r.status_code == 201
    assert r.json()["telefono"] is None and r.json()["direccion"] is None


def test_crear_limpia_espacios_y_vacios(auth_client, admin_headers, modulo):
    r = crear(auth_client, admin_headers, modulo, "  Alfa  ", telefono="   ", direccion="")
    assert r.status_code == 201
    assert r.json()["nombre"] == "Alfa"
    assert r.json()["telefono"] is None and r.json()["direccion"] is None


def test_se_permiten_nombres_repetidos(auth_client, admin_headers, modulo):
    assert crear(auth_client, admin_headers, modulo, "Alfa").status_code == 201
    assert crear(auth_client, admin_headers, modulo, "Alfa").status_code == 201


@pytest.mark.parametrize("telefono", ["3203200581", "+57 320 320 0581", "(601) 555-1234", "601.555.1234"])
def test_telefonos_validos(auth_client, admin_headers, modulo, telefono):
    assert crear(auth_client, admin_headers, modulo, telefono=telefono).status_code == 201


@pytest.mark.parametrize("telefono", ["abc", "320-ABC-0581", "12345", "1" * 16, "320;0581123", "ext. 12"])
def test_telefonos_invalidos(auth_client, admin_headers, modulo, telefono):
    r = crear(auth_client, admin_headers, modulo, telefono=telefono)
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


@pytest.mark.parametrize("cuerpo", [
    {},
    {"nombre": ""},
    {"nombre": "   "},
    {"nombre": "x" * 121},
    {"nombre": "A", "direccion": "d" * 256},
    {"nombre": "A", "telefono": "1" * 31},
    {"nombre": "A", "activo": False},       # al crear siempre queda activo
    {"nombre": "A", "campo_inventado": 1},  # campos desconocidos se rechazan
    {"nombre": 123},
])
def test_crear_con_datos_invalidos(auth_client, admin_headers, modulo, cuerpo):
    r = auth_client.post(modulo["url"], json=cuerpo, headers=admin_headers)
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


def test_proveedor_no_acepta_contacto_pero_tienda_si(auth_client, admin_headers):
    prov = auth_client.post("/api/v1/proveedores", json={"nombre": "A", "contacto": "X"}, headers=admin_headers)
    tienda = auth_client.post("/api/v1/tiendas", json={"nombre": "A", "contacto": "X"}, headers=admin_headers)
    assert prov.status_code == 422
    assert tienda.status_code == 201 and tienda.json()["contacto"] == "X"


def test_tienda_contacto_muy_largo(auth_client, admin_headers):
    r = auth_client.post("/api/v1/tiendas", json={"nombre": "A", "contacto": "c" * 121}, headers=admin_headers)
    assert r.status_code == 422


# ---------- listar ----------

def _sembrar(client, headers, modulo):
    for nombre in ["Delta", "Alfa", "Charlie", "Bravo"]:
        crear(client, headers, modulo, nombre)


def test_listar_ordenado_por_nombre_con_total(auth_client, admin_headers, modulo):
    _sembrar(auth_client, admin_headers, modulo)
    r = auth_client.get(modulo["url"], headers=admin_headers)
    assert r.status_code == 200
    cuerpo = r.json()
    assert [x["nombre"] for x in cuerpo["items"]] == ["Alfa", "Bravo", "Charlie", "Delta"]
    assert (cuerpo["total"], cuerpo["limit"], cuerpo["offset"]) == (4, 50, 0)


def test_listar_filtra_por_activo(auth_client, admin_headers, modulo):
    _sembrar(auth_client, admin_headers, modulo)
    auth_client.patch(f"{modulo['url']}/1", json={"activo": False}, headers=admin_headers)  # Delta
    activos = auth_client.get(modulo["url"], params={"activo": True}, headers=admin_headers).json()
    inactivos = auth_client.get(modulo["url"], params={"activo": False}, headers=admin_headers).json()
    assert activos["total"] == 3 and inactivos["total"] == 1
    assert inactivos["items"][0]["nombre"] == "Delta"


def test_listar_busca_por_texto(auth_client, admin_headers, modulo):
    _sembrar(auth_client, admin_headers, modulo)
    r = auth_client.get(modulo["url"], params={"q": "harl"}, headers=admin_headers).json()
    assert [x["nombre"] for x in r["items"]] == ["Charlie"]


def test_busqueda_trata_porcentaje_como_texto_literal(auth_client, admin_headers, modulo):
    _sembrar(auth_client, admin_headers, modulo)
    crear(auth_client, admin_headers, modulo, "Oferta 50%")
    r = auth_client.get(modulo["url"], params={"q": "%"}, headers=admin_headers).json()
    assert [x["nombre"] for x in r["items"]] == ["Oferta 50%"]


def test_listar_pagina(auth_client, admin_headers, modulo):
    _sembrar(auth_client, admin_headers, modulo)
    r = auth_client.get(modulo["url"], params={"limit": 2, "offset": 1}, headers=admin_headers).json()
    assert [x["nombre"] for x in r["items"]] == ["Bravo", "Charlie"]
    assert r["total"] == 4


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 201}, {"offset": -1}, {"activo": "quizas"}])
def test_listar_con_parametros_invalidos(auth_client, admin_headers, modulo, params):
    assert auth_client.get(modulo["url"], params=params, headers=admin_headers).status_code == 422


# ---------- consultar ----------

def test_obtener(auth_client, admin_headers, modulo):
    crear(auth_client, admin_headers, modulo, "Alfa")
    r = auth_client.get(f"{modulo['url']}/1", headers=admin_headers)
    assert r.status_code == 200 and r.json()["nombre"] == "Alfa"


def test_obtener_inexistente_da_404(auth_client, admin_headers, modulo):
    r = auth_client.get(f"{modulo['url']}/999", headers=admin_headers)
    assert r.status_code == 404
    assert r.json()["error"]["code"] == modulo["no_existe"]


def test_id_no_numerico_da_422(auth_client, admin_headers, modulo):
    assert auth_client.get(f"{modulo['url']}/abc", headers=admin_headers).status_code == 422


# ---------- actualizar / desactivar ----------

def test_actualizar_parcial_no_toca_los_otros_campos(auth_client, admin_headers, modulo):
    crear(auth_client, admin_headers, modulo, "Alfa", telefono="3203200581", direccion="Calle 1")
    r = auth_client.patch(f"{modulo['url']}/1", json={"nombre": "Alfa 2"}, headers=admin_headers).json()
    assert r["nombre"] == "Alfa 2"
    assert r["telefono"] == "3203200581" and r["direccion"] == "Calle 1" and r["activo"] is True


def test_actualizar_telefono_y_direccion(auth_client, admin_headers, modulo):
    crear(auth_client, admin_headers, modulo)
    r = auth_client.patch(f"{modulo['url']}/1", json={"telefono": "601 555 1234", "direccion": "Av. 5"},
                          headers=admin_headers)
    assert r.status_code == 200
    assert r.json()["telefono"] == "601 555 1234" and r.json()["direccion"] == "Av. 5"


def test_null_borra_los_campos_opcionales(auth_client, admin_headers, modulo):
    crear(auth_client, admin_headers, modulo, "Alfa", telefono="3203200581", direccion="Calle 1")
    r = auth_client.patch(f"{modulo['url']}/1", json={"telefono": None, "direccion": None},
                          headers=admin_headers).json()
    assert r["telefono"] is None and r["direccion"] is None


def test_desactivar_y_reactivar(auth_client, admin_headers, modulo):
    crear(auth_client, admin_headers, modulo)
    url = f"{modulo['url']}/1"
    assert auth_client.patch(url, json={"activo": False}, headers=admin_headers).json()["activo"] is False
    assert auth_client.get(url, headers=admin_headers).json()["activo"] is False  # sigue consultable
    assert auth_client.patch(url, json={"activo": True}, headers=admin_headers).json()["activo"] is True


def test_tienda_actualiza_contacto(auth_client, admin_headers):
    auth_client.post("/api/v1/tiendas", json={"nombre": "A", "contacto": "Ana"}, headers=admin_headers)
    r = auth_client.patch("/api/v1/tiendas/1", json={"contacto": "Beto"}, headers=admin_headers).json()
    assert r["contacto"] == "Beto"
    assert auth_client.patch("/api/v1/tiendas/1", json={"contacto": None}, headers=admin_headers).json()["contacto"] is None


@pytest.mark.parametrize("cuerpo", [
    {},
    {"nombre": None},
    {"activo": None},
    {"nombre": "  "},
    {"telefono": "abc"},
    {"activo": "quizas"},
    {"id": 5},
    {"nobre": "typo"},
])
def test_actualizar_con_datos_invalidos(auth_client, admin_headers, modulo, cuerpo):
    crear(auth_client, admin_headers, modulo)
    r = auth_client.patch(f"{modulo['url']}/1", json=cuerpo, headers=admin_headers)
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


def test_actualizar_inexistente_da_404(auth_client, admin_headers, modulo):
    r = auth_client.patch(f"{modulo['url']}/999", json={"activo": False}, headers=admin_headers)
    assert r.status_code == 404
    assert r.json()["error"]["code"] == modulo["no_existe"]


def test_proveedores_y_tiendas_no_se_mezclan(auth_client, admin_headers):
    auth_client.post("/api/v1/proveedores", json={"nombre": "Solo proveedor"}, headers=admin_headers)
    assert auth_client.get("/api/v1/tiendas", headers=admin_headers).json()["total"] == 0
    assert auth_client.get("/api/v1/tiendas/1", headers=admin_headers).status_code == 404
