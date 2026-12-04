from datetime import timedelta

import pytest

from app.tiempo import hoy_colombia

URL = "/api/v1/pedidos"


# ---------- protección y rutas que no existen ----------

@pytest.mark.parametrize("metodo,sufijo", [
    ("get", ""), ("post", ""), ("get", "/1"), ("post", "/1/cancelar"), ("post", "/1/cerrar"), ("post", "/1/reabrir"),
])
def test_todas_las_rutas_exigen_sesion(auth_client, metodo, sufijo):
    r = getattr(auth_client, metodo)(URL + sufijo)
    assert r.status_code == 401 and r.json()["error"]["code"] == "not_authenticated"


@pytest.mark.parametrize("metodo", ["patch", "put", "delete"])
def test_un_pedido_no_se_edita_ni_se_borra(negocio, metodo):
    negocio.pedir()
    assert getattr(negocio.c, metodo)(f"{URL}/1", headers=negocio.h).status_code == 405


# ---------- crear ----------

def test_crear_pedido_no_mueve_inventario(negocio):
    negocio.cargar_camion()
    antes = negocio.contar()
    saldos_antes = (negocio.saldo("Primera", "Bodega"), negocio.saldo("Primera", "Camión"))
    r = negocio.pedir(lineas={"Primera": (40, 20000), "Extra": (20, 26000.50)}, observaciones="Para el sábado")
    assert r.status_code == 201
    p = r.json()
    assert p["id"] == 1 and p["estado"] == "ABIERTO" and p["observaciones"] == "Para el sábado"
    assert p["tienda"] == {"id": negocio.tiendas["A"], "nombre": "Tienda A"}
    assert p["bolsas_solicitadas"] == 60 and p["bolsas_entregadas"] == 0
    assert p["valor_acordado"] == 40 * 20000 + 20 * 26000.50 and p["valor_entregado"] == 0
    assert p["entregas"] == [] and p["creado_en"].endswith("Z")
    primera = p["detalles"][0]
    assert (primera["producto"], primera["cantidad_solicitada"], primera["precio_acordado"]) == ("Primera", 40, 20000)
    assert (primera["cantidad_entregada"], primera["cantidad_pendiente"], primera["valor_acordado"]) == (0, 40, 800000)
    assert negocio.contar() == antes  # ni entregas ni movimientos
    assert (negocio.saldo("Primera", "Bodega"), negocio.saldo("Primera", "Camión")) == saldos_antes


def test_sin_fecha_usa_hoy_y_acepta_fechas_pasadas(negocio):
    assert negocio.pedir().json()["fecha"] == hoy_colombia().isoformat()
    ayer = (hoy_colombia() - timedelta(days=1)).isoformat()
    assert negocio.pedir(fecha=ayer).json()["fecha"] == ayer


def test_limpia_espacios_y_vacios(negocio):
    p = negocio.pedir(observaciones="  hola  ").json()
    assert p["observaciones"] == "hola"
    assert negocio.pedir(observaciones="   ").json()["observaciones"] is None


def test_dinero_exacto_con_decimales(negocio):
    p = negocio.pedir(lineas={"Primera": (3, 19999.99)}).json()
    assert p["valor_acordado"] == 59999.97


def test_tienda_inexistente_o_inactiva(negocio):
    r = negocio.c.post(URL, headers=negocio.h, json={"tienda_id": 999, "lineas": [
        {"producto_id": negocio.productos["Primera"], "cantidad_bolsas": 1, "precio_acordado": 1}]})
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_store"
    negocio.c.patch(f"/api/v1/tiendas/{negocio.tiendas['A']}", json={"activo": False}, headers=negocio.h)
    r = negocio.pedir("A")
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_store"
    assert negocio.pedir("B").status_code == 201


def test_productos_inexistente_o_inactivo_se_reportan_por_linea(negocio):
    negocio.c.patch(f"/api/v1/productos/{negocio.productos['Pica']}", json={"activo": False}, headers=negocio.h)
    r = negocio.c.post(URL, headers=negocio.h, json={"tienda_id": negocio.tiendas["A"], "lineas": [
        {"producto_id": negocio.productos["Primera"], "cantidad_bolsas": 1, "precio_acordado": 1},
        {"producto_id": negocio.productos["Pica"], "cantidad_bolsas": 1, "precio_acordado": 1},
        {"producto_id": 999, "cantidad_bolsas": 1, "precio_acordado": 1}]})
    error = r.json()["error"]
    assert r.status_code == 422 and error["code"] == "invalid_products"
    assert [(d["linea"], d["mensaje"]) for d in error["details"]] == [(2, "El producto está inactivo."), (3, "El producto no existe.")]
    assert negocio.c.get(URL, headers=negocio.h).json()["total"] == 0


def test_producto_repetido(negocio):
    r = negocio.c.post(URL, headers=negocio.h, json={"tienda_id": negocio.tiendas["A"], "lineas": [
        {"producto_id": negocio.productos["Primera"], "cantidad_bolsas": 1, "precio_acordado": 1}] * 2})
    assert r.status_code == 422 and "repetidos" in r.json()["error"]["details"][0]["mensaje"]


@pytest.mark.parametrize("linea", [
    {"producto_id": 1, "cantidad_bolsas": 0, "precio_acordado": 100},
    {"producto_id": 1, "cantidad_bolsas": -1, "precio_acordado": 100},
    {"producto_id": 1, "cantidad_bolsas": 2.5, "precio_acordado": 100},
    {"producto_id": 1, "cantidad_bolsas": 1, "precio_acordado": 0},
    {"producto_id": 1, "cantidad_bolsas": 1, "precio_acordado": -5},
    {"producto_id": 1, "cantidad_bolsas": 1, "precio_acordado": 100.123},
    {"producto_id": 1, "cantidad_bolsas": 1},                                         # falta el precio
    {"producto_id": 1, "cantidad_bolsas": 1, "precio_acordado": 100, "descuento": 1},  # campo desconocido
])
def test_lineas_invalidas(negocio, linea):
    r = negocio.c.post(URL, json={"tienda_id": negocio.tiendas["A"], "lineas": [linea]}, headers=negocio.h)
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


@pytest.mark.parametrize("extra", [
    {"lineas": []},
    {"fecha": (hoy_colombia() + timedelta(days=1)).isoformat()},
    {"fecha": "ayer"},
    {"observaciones": "o" * 501},
    {"tienda_id": 0},
    {"campo_inventado": 1},
])
def test_cabecera_invalida(negocio, extra):
    cuerpo = {"tienda_id": negocio.tiendas["A"], "lineas": [
        {"producto_id": negocio.productos["Primera"], "cantidad_bolsas": 1, "precio_acordado": 1}], **extra}
    r = negocio.c.post(URL, json=cuerpo, headers=negocio.h)
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


# ---------- consultar ----------

def test_obtener_y_404(negocio):
    negocio.pedir()
    assert negocio.c.get(f"{URL}/1", headers=negocio.h).json()["detalles"][0]["producto"] == "Primera"
    r = negocio.c.get(f"{URL}/999", headers=negocio.h)
    assert r.status_code == 404 and r.json()["error"]["code"] == "order_not_found"
    assert negocio.c.get(f"{URL}/abc", headers=negocio.h).status_code == 422


def _tres_pedidos(negocio):
    hoy = hoy_colombia()
    negocio.pedir("A", fecha=(hoy - timedelta(days=10)).isoformat(), lineas={"Primera": (40, 20000), "Extra": (20, 26000)})  # 1
    negocio.pedir("B", fecha=(hoy - timedelta(days=2)).isoformat(), lineas={"Segunda": (10, 15000)})                          # 2
    negocio.pedir("A", fecha=hoy.isoformat(), lineas={"Pica": (5, 9000)})                                                    # 3
    return hoy


def test_listar_ordenado_con_totales(negocio):
    _tres_pedidos(negocio)
    r = negocio.c.get(URL, headers=negocio.h).json()
    assert [p["id"] for p in r["items"]] == [3, 2, 1] and (r["total"], r["limit"], r["offset"]) == (3, 50, 0)
    primero = r["items"][2]
    assert (primero["tienda"], primero["estado"], primero["lineas"]) == ("Tienda A", "ABIERTO", 2)
    assert (primero["bolsas_solicitadas"], primero["bolsas_entregadas"], primero["bolsas_pendientes"]) == (60, 0, 60)
    assert primero["valor_acordado"] == 40 * 20000 + 20 * 26000


def test_listar_filtra(negocio):
    hoy = _tres_pedidos(negocio)
    negocio.c.post(f"{URL}/2/cancelar", headers=negocio.h)
    ids = lambda **p: [x["id"] for x in negocio.c.get(URL, params=p, headers=negocio.h).json()["items"]]
    assert ids(estado="CANCELADO") == [2] and ids(estado="ABIERTO") == [3, 1]
    assert ids(tienda_id=negocio.tiendas["A"]) == [3, 1]
    assert ids(desde=(hoy - timedelta(days=5)).isoformat()) == [3, 2]
    assert ids(hasta=(hoy - timedelta(days=5)).isoformat()) == [1]
    dia = (hoy - timedelta(days=2)).isoformat()
    assert ids(desde=dia, hasta=dia) == [2]


def test_listar_pagina(negocio):
    _tres_pedidos(negocio)
    r = negocio.c.get(URL, params={"limit": 1, "offset": 1}, headers=negocio.h).json()
    assert [p["id"] for p in r["items"]] == [2] and r["total"] == 3


@pytest.mark.parametrize("params", [
    {"estado": "ENTREGADO"}, {"desde": "2026-12-31", "hasta": "2026-01-01"}, {"limit": 0}, {"limit": 201}, {"offset": -1}, {"tienda_id": 0},
])
def test_listar_con_parametros_invalidos(negocio, params):
    assert negocio.c.get(URL, params=params, headers=negocio.h).status_code == 422


# ---------- estados ----------

def test_cancelar_un_pedido_sin_entregas(negocio):
    negocio.pedir()
    r = negocio.c.post(f"{URL}/1/cancelar", headers=negocio.h)
    assert r.status_code == 200 and r.json()["estado"] == "CANCELADO"
    again = negocio.c.post(f"{URL}/1/cancelar", headers=negocio.h)
    assert again.status_code == 409 and again.json()["error"]["code"] == "order_not_open"


def test_no_se_cancela_un_pedido_con_entregas(negocio):
    negocio.cargar_camion()
    negocio.pedir()
    assert negocio.entregar(1, {"Primera": 10}).status_code == 201
    r = negocio.c.post(f"{URL}/1/cancelar", headers=negocio.h)
    assert r.status_code == 409 and r.json()["error"]["code"] == "order_has_deliveries"
    assert negocio.c.get(f"{URL}/1", headers=negocio.h).json()["estado"] == "ABIERTO"


def test_cerrar_y_reabrir(negocio):
    negocio.pedir()
    assert negocio.c.post(f"{URL}/1/cerrar", headers=negocio.h).json()["estado"] == "CERRADO"
    r = negocio.c.post(f"{URL}/1/cerrar", headers=negocio.h)
    assert r.status_code == 409 and r.json()["error"]["code"] == "order_not_open"
    assert negocio.c.post(f"{URL}/1/reabrir", headers=negocio.h).json()["estado"] == "ABIERTO"
    r = negocio.c.post(f"{URL}/1/reabrir", headers=negocio.h)
    assert r.status_code == 409 and r.json()["error"]["code"] == "order_not_closed"


def test_un_pedido_cancelado_no_se_cierra_ni_se_reabre(negocio):
    negocio.pedir()
    negocio.c.post(f"{URL}/1/cancelar", headers=negocio.h)
    assert negocio.c.post(f"{URL}/1/cerrar", headers=negocio.h).status_code == 409
    assert negocio.c.post(f"{URL}/1/reabrir", headers=negocio.h).json()["error"]["code"] == "order_not_closed"


@pytest.mark.parametrize("accion", ["cancelar", "cerrar", "reabrir"])
def test_acciones_sobre_un_pedido_inexistente(negocio, accion):
    r = negocio.c.post(f"{URL}/999/{accion}", headers=negocio.h)
    assert r.status_code == 404 and r.json()["error"]["code"] == "order_not_found"


def test_la_lista_muestra_lo_entregado_y_lo_pendiente(negocio):
    negocio.cargar_camion()
    negocio.pedir(lineas={"Primera": (40, 20000)})
    negocio.entregar(1, {"Primera": 25})
    fila = negocio.c.get(URL, headers=negocio.h).json()["items"][0]
    assert (fila["bolsas_solicitadas"], fila["bolsas_entregadas"], fila["bolsas_pendientes"]) == (40, 25, 15)
