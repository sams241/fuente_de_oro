import pytest

URL = "/api/v1/productos"


def crear(client, headers, nombre="Pica", **extra):
    return client.post(URL, json={"nombre": nombre, **extra}, headers=headers)


# ---------- protección ----------

@pytest.mark.parametrize("metodo,ruta", [
    ("get", URL), ("post", URL), ("get", f"{URL}/1"), ("patch", f"{URL}/1"),
])
def test_todas_las_rutas_exigen_sesion(auth_client, metodo, ruta):
    r = getattr(auth_client, metodo)(ruta)
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "not_authenticated"


def test_no_existe_delete(auth_client, admin_headers):
    crear(auth_client, admin_headers)
    assert auth_client.delete(f"{URL}/1", headers=admin_headers).status_code == 405


# ---------- crear ----------

def test_crear_producto(auth_client, admin_headers):
    r = crear(auth_client, admin_headers, "Pica", descripcion="Plátano pica")
    assert r.status_code == 201
    assert r.json() == {"id": 1, "nombre": "Pica", "descripcion": "Plátano pica", "activo": True}


def test_crear_limpia_espacios_y_descripcion_vacia(auth_client, admin_headers):
    r = crear(auth_client, admin_headers, "  Pica  ", descripcion="   ")
    assert r.status_code == 201
    assert r.json()["nombre"] == "Pica"
    assert r.json()["descripcion"] is None


def test_crear_duplicado_ignora_mayusculas(auth_client, admin_headers):
    crear(auth_client, admin_headers, "Pica")
    r = crear(auth_client, admin_headers, "pICA")
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "duplicate_name"


@pytest.mark.parametrize("cuerpo", [
    {},
    {"nombre": ""},
    {"nombre": "   "},
    {"nombre": "x" * 51},
    {"nombre": "A", "descripcion": "d" * 256},
    {"nombre": "A", "activo": False},      # al crear siempre queda activo
    {"nombre": "A", "campo_inventado": 1},  # campos desconocidos se rechazan
    {"nombre": 123},
])
def test_crear_con_datos_invalidos(auth_client, admin_headers, cuerpo):
    r = auth_client.post(URL, json=cuerpo, headers=admin_headers)
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


# ---------- listar ----------

def _sembrar(client, headers):
    for nombre in ["Segunda", "Extra", "Primera", "Pica"]:
        crear(client, headers, nombre)


def test_listar_ordenado_por_nombre_con_total(auth_client, admin_headers):
    _sembrar(auth_client, admin_headers)
    r = auth_client.get(URL, headers=admin_headers)
    assert r.status_code == 200
    cuerpo = r.json()
    assert [p["nombre"] for p in cuerpo["items"]] == ["Extra", "Pica", "Primera", "Segunda"]
    assert (cuerpo["total"], cuerpo["limit"], cuerpo["offset"]) == (4, 50, 0)


def test_listar_filtra_por_activo(auth_client, admin_headers):
    _sembrar(auth_client, admin_headers)
    auth_client.patch(f"{URL}/1", json={"activo": False}, headers=admin_headers)
    activos = auth_client.get(URL, params={"activo": True}, headers=admin_headers).json()
    inactivos = auth_client.get(URL, params={"activo": False}, headers=admin_headers).json()
    assert activos["total"] == 3 and inactivos["total"] == 1
    assert inactivos["items"][0]["nombre"] == "Segunda"


def test_listar_busca_por_texto(auth_client, admin_headers):
    _sembrar(auth_client, admin_headers)
    r = auth_client.get(URL, params={"q": "prim"}, headers=admin_headers).json()
    assert [p["nombre"] for p in r["items"]] == ["Primera"]


def test_busqueda_trata_porcentaje_como_texto_literal(auth_client, admin_headers):
    _sembrar(auth_client, admin_headers)
    crear(auth_client, admin_headers, "Especial 100%")
    r = auth_client.get(URL, params={"q": "%"}, headers=admin_headers).json()
    assert [p["nombre"] for p in r["items"]] == ["Especial 100%"]


def test_listar_pagina(auth_client, admin_headers):
    _sembrar(auth_client, admin_headers)
    r = auth_client.get(URL, params={"limit": 2, "offset": 1}, headers=admin_headers).json()
    assert [p["nombre"] for p in r["items"]] == ["Pica", "Primera"]
    assert r["total"] == 4


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 201}, {"offset": -1}, {"activo": "quizas"}])
def test_listar_con_parametros_invalidos(auth_client, admin_headers, params):
    assert auth_client.get(URL, params=params, headers=admin_headers).status_code == 422


# ---------- consultar ----------

def test_obtener_producto(auth_client, admin_headers):
    crear(auth_client, admin_headers, "Pica")
    r = auth_client.get(f"{URL}/1", headers=admin_headers)
    assert r.status_code == 200 and r.json()["nombre"] == "Pica"


def test_obtener_inexistente_da_404(auth_client, admin_headers):
    r = auth_client.get(f"{URL}/999", headers=admin_headers)
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "product_not_found"


def test_id_no_numerico_da_422(auth_client, admin_headers):
    assert auth_client.get(f"{URL}/abc", headers=admin_headers).status_code == 422


# ---------- actualizar / desactivar ----------

def test_actualizar_nombre_y_descripcion(auth_client, admin_headers):
    crear(auth_client, admin_headers, "Pica")
    r = auth_client.patch(f"{URL}/1", json={"nombre": "Pica grande", "descripcion": "Nueva"}, headers=admin_headers)
    assert r.status_code == 200
    assert r.json()["nombre"] == "Pica grande" and r.json()["descripcion"] == "Nueva"


def test_actualizar_parcial_no_toca_los_otros_campos(auth_client, admin_headers):
    crear(auth_client, admin_headers, "Pica", descripcion="Original")
    r = auth_client.patch(f"{URL}/1", json={"nombre": "Pica 2"}, headers=admin_headers).json()
    assert r["descripcion"] == "Original" and r["activo"] is True


def test_descripcion_null_la_borra(auth_client, admin_headers):
    crear(auth_client, admin_headers, "Pica", descripcion="Original")
    r = auth_client.patch(f"{URL}/1", json={"descripcion": None}, headers=admin_headers).json()
    assert r["descripcion"] is None


def test_desactivar_y_reactivar(auth_client, admin_headers):
    crear(auth_client, admin_headers, "Pica")
    assert auth_client.patch(f"{URL}/1", json={"activo": False}, headers=admin_headers).json()["activo"] is False
    assert auth_client.get(f"{URL}/1", headers=admin_headers).json()["activo"] is False  # sigue consultable
    assert auth_client.patch(f"{URL}/1", json={"activo": True}, headers=admin_headers).json()["activo"] is True


def test_renombrar_a_un_nombre_de_otro_da_409(auth_client, admin_headers):
    crear(auth_client, admin_headers, "Pica")
    crear(auth_client, admin_headers, "Extra")
    r = auth_client.patch(f"{URL}/2", json={"nombre": "PICA"}, headers=admin_headers)
    assert r.status_code == 409


def test_conservar_el_propio_nombre_no_es_conflicto(auth_client, admin_headers):
    crear(auth_client, admin_headers, "Pica")
    r = auth_client.patch(f"{URL}/1", json={"nombre": "PICA"}, headers=admin_headers)
    assert r.status_code == 200 and r.json()["nombre"] == "PICA"


@pytest.mark.parametrize("cuerpo", [
    {},
    {"nombre": None},
    {"activo": None},
    {"nombre": "  "},
    {"activo": "quizas"},
    {"id": 5},
    {"nobre": "typo"},
])
def test_actualizar_con_datos_invalidos(auth_client, admin_headers, cuerpo):
    crear(auth_client, admin_headers, "Pica")
    r = auth_client.patch(f"{URL}/1", json=cuerpo, headers=admin_headers)
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


def test_actualizar_inexistente_da_404(auth_client, admin_headers):
    r = auth_client.patch(f"{URL}/999", json={"activo": False}, headers=admin_headers)
    assert r.status_code == 404
