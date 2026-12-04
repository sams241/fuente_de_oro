from datetime import datetime, time, timedelta

import pytest
from sqlalchemy import select

from app.models import MovimientoInventario, Ubicacion
from app.services import entregas as servicio
from app.tiempo import hoy_colombia

URL = "/api/v1/entregas"
LLAVE = "entrega-0001-aaaa"


@pytest.fixture
def n(negocio):
    """Negocio con stock: Bodega Primera 50, Extra 30, Segunda 80 | Camión Primera 50, Extra 30. Pedido 1 de la tienda A:
    Primera 40 a $20.000 y Extra 20 a $26.000."""
    negocio.cargar_camion()
    assert negocio.pedir(lineas={"Primera": (40, 20000), "Extra": (20, 26000)}).status_code == 201
    return negocio


# ---------- protección ----------

@pytest.mark.parametrize("metodo,sufijo", [("get", ""), ("post", ""), ("get", "/1")])
def test_todas_las_rutas_exigen_sesion(auth_client, metodo, sufijo):
    r = getattr(auth_client, metodo)(URL + sufijo)
    assert r.status_code == 401 and r.json()["error"]["code"] == "not_authenticated"


@pytest.mark.parametrize("metodo", ["patch", "put", "delete"])
def test_una_entrega_no_se_edita_ni_se_borra(n, metodo):
    n.entregar(1, {"Primera": 10})
    assert getattr(n.c, metodo)(f"{URL}/1", headers=n.h).status_code == 405


# ---------- el caso normal: entrega parcial ----------

def test_entrega_parcial_descuenta_del_camion_y_muestra_lo_pendiente(n):
    antes = n.contar()
    r = n.entregar(1, {"Primera": 30, "Extra": (20, 25000)}, recibido_por="Doña Marta", observaciones="Todo bien")
    assert r.status_code == 201
    e = r.json()
    assert e["id"] == 1 and e["recibido_por"] == "Doña Marta" and e["creado_en"].endswith("Z")
    assert e["total_bolsas"] == 50 and e["total_valor"] == 30 * 20000 + 20 * 25000 and e["advertencias"] == []
    por_producto = {d["producto"]: d for d in e["detalles"]}
    assert (por_producto["Primera"]["precio_acordado"], por_producto["Primera"]["precio_venta_unitario"]) == (20000, 20000)  # por defecto
    assert (por_producto["Extra"]["precio_acordado"], por_producto["Extra"]["precio_venta_unitario"]) == (26000, 25000)    # negociado
    assert por_producto["Extra"]["subtotal"] == 500000

    pedido = {d["producto"]: d for d in e["pedido"]["detalles"]}
    assert (pedido["Primera"]["cantidad_entregada"], pedido["Primera"]["cantidad_pendiente"]) == (30, 10)
    assert (pedido["Extra"]["cantidad_entregada"], pedido["Extra"]["cantidad_pendiente"]) == (20, 0)
    assert e["pedido"]["estado"] == "ABIERTO" and e["pedido"]["tienda"]["nombre"] == "Tienda A"

    assert tuple(b - a for a, b in zip(antes, n.contar())) == (1, 2, 2)  # 1 entrega, 2 líneas, 2 movimientos
    assert (n.saldo("Primera", "Camión"), n.saldo("Extra", "Camión")) == (20, 10)
    assert (n.saldo("Primera", "Bodega"), n.saldo("Extra", "Bodega")) == (50, 30)  # la bodega no se toca


def test_la_salida_es_negativa_en_el_camion_y_esta_enlazada(n, sesiones):
    n.entregar(1, {"Primera": 30})
    with sesiones() as db:
        fila = db.execute(select(MovimientoInventario.tipo, MovimientoInventario.ubicacion_id, MovimientoInventario.cantidad,
                                 MovimientoInventario.detalle_entrega_id)
                          .where(MovimientoInventario.detalle_entrega_id.is_not(None))).one()
    assert (fila[0], fila[1], fila[2]) == ("SALIDA_ENTREGA", n.camion, -30) and fila[3] is not None


def test_una_segunda_entrega_completa_el_pedido(n):
    n.entregar(1, {"Primera": 30})
    r = n.entregar(1, {"Primera": 10, "Extra": 20}).json()
    pedido = {d["producto"]: d for d in r["pedido"]["detalles"]}
    assert (pedido["Primera"]["cantidad_entregada"], pedido["Primera"]["cantidad_pendiente"]) == (40, 0)  # acumulado de las dos
    detalle = n.c.get("/api/v1/pedidos/1", headers=n.h).json()
    assert detalle["bolsas_entregadas"] == 60 and len(detalle["entregas"]) == 2
    assert [e["total_bolsas"] for e in detalle["entregas"]] == [30, 30]


def test_se_puede_entregar_mas_de_lo_pedido(n):
    r = n.entregar(1, {"Primera": 45})
    assert r.status_code == 201
    linea = {d["producto"]: d for d in r.json()["pedido"]["detalles"]}["Primera"]
    assert (linea["cantidad_solicitada"], linea["cantidad_entregada"], linea["cantidad_pendiente"]) == (40, 45, -5)


def test_el_precio_de_venta_por_defecto_es_el_acordado(n):
    assert n.entregar(1, {"Primera": 10}).json()["detalles"][0]["precio_venta_unitario"] == 20000


def test_dinero_exacto_con_decimales(n):
    assert n.entregar(1, {"Primera": (3, 19999.99)}).json()["total_valor"] == 59999.97


def test_el_valor_entregado_usa_el_precio_real_no_el_acordado(n):
    n.entregar(1, {"Extra": (10, 24000)})
    p = n.c.get("/api/v1/pedidos/1", headers=n.h).json()
    extra = {d["producto"]: d for d in p["detalles"]}["Extra"]
    assert (extra["valor_acordado"], extra["valor_entregado"]) == (520000, 240000)
    assert p["valor_entregado"] == 240000


# ---------- fechas ----------

def test_sin_fecha_usa_hoy(n):
    assert n.entregar(1, {"Primera": 1}).json()["fecha"] == hoy_colombia().isoformat()


def test_entrega_de_otro_dia_registra_el_movimiento_a_mediodia_de_colombia(n, sesiones):
    fecha = hoy_colombia() - timedelta(days=3)
    assert n.entregar(1, {"Primera": 1}, fecha=fecha.isoformat()).status_code == 201
    with sesiones() as db:
        momento = db.scalar(select(MovimientoInventario.fecha_hora).where(MovimientoInventario.detalle_entrega_id.is_not(None)))
    assert momento == datetime.combine(fecha, time(17, 0))


# ---------- el pedido debe admitir entregas ----------

@pytest.mark.parametrize("accion,estado", [("cerrar", "cerrado"), ("cancelar", "cancelado")])
def test_un_pedido_cerrado_o_cancelado_no_admite_entregas(n, accion, estado):
    n.c.post(f"/api/v1/pedidos/1/{accion}", headers=n.h)
    antes = n.contar()
    r = n.entregar(1, {"Primera": 1})
    assert r.status_code == 409 and r.json()["error"]["code"] == "order_not_open" and estado in r.json()["error"]["message"]
    assert n.contar() == antes


def test_un_pedido_reabierto_vuelve_a_admitir_entregas(n):
    n.c.post("/api/v1/pedidos/1/cerrar", headers=n.h)
    n.c.post("/api/v1/pedidos/1/reabrir", headers=n.h)
    assert n.entregar(1, {"Primera": 1}).status_code == 201


def test_pedido_inexistente(n):
    r = n.entregar(999, {"Primera": 1})
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_order"


def test_producto_que_no_esta_en_el_pedido(n):
    antes = n.contar()
    r = n.entregar(1, {"Primera": 5, "Segunda": 5})
    assert r.status_code == 422
    e = r.json()["error"]
    assert e["code"] == "invalid_products" and [(d["linea"], d["mensaje"]) for d in e["details"]] == [(2, "El producto no está en el pedido.")]
    assert n.contar() == antes  # la línea válida tampoco se guardó


def test_un_producto_desactivado_despues_del_pedido_se_puede_entregar(n):
    n.c.patch(f"/api/v1/productos/{n.productos['Primera']}", json={"activo": False}, headers=n.h)
    assert n.entregar(1, {"Primera": 5}).status_code == 201


# ---------- regla de saldo negativo (sobre el CAMIÓN) ----------

def test_saldo_insuficiente_en_el_camion_avisa_y_no_guarda_nada(n):
    antes = n.contar()
    r = n.entregar(1, {"Primera": 60})  # el camión tiene 50
    assert r.status_code == 409
    e = r.json()["error"]
    assert e["code"] == "insufficient_stock" and "confirmar_saldo_negativo" in e["message"]
    assert e["details"] == [{"linea": 1, "producto_id": n.productos["Primera"], "producto": "Primera",
                             "disponible": 50, "solicitado": 60, "saldo_resultante": -10}]
    assert n.contar() == antes and n.saldo("Primera", "Camión") == 50


def test_el_aviso_solo_lista_las_lineas_con_problema_y_no_guarda_las_buenas(n):
    antes = n.contar()
    r = n.entregar(1, {"Primera": 10, "Extra": 31})  # Extra: hay 30 en el camión
    assert [(d["linea"], d["producto"]) for d in r.json()["error"]["details"]] == [(2, "Extra")]
    assert n.contar() == antes


def test_lo_que_hay_en_bodega_no_cuenta_para_entregar(n):
    n.pedir(lineas={"Segunda": (10, 15000)})  # Segunda: 80 en Bodega, 0 en el camión
    r = n.entregar(2, {"Segunda": 10})
    assert r.status_code == 409 and r.json()["error"]["details"][0]["disponible"] == 0


def test_confirmando_se_registra_con_saldo_negativo_y_devuelve_advertencias(n):
    r = n.entregar(1, {"Primera": 60}, confirmar_saldo_negativo=True)
    assert r.status_code == 201
    assert r.json()["advertencias"] == [{"linea": 1, "producto_id": n.productos["Primera"], "producto": "Primera",
                                         "disponible": 50, "solicitado": 60, "saldo_resultante": -10}]
    assert n.saldo("Primera", "Camión") == -10


def test_confirmar_sin_necesidad_no_agrega_advertencias(n):
    r = n.entregar(1, {"Primera": 10}, confirmar_saldo_negativo=True)
    assert r.status_code == 201 and r.json()["advertencias"] == []


def test_entregar_justo_lo_disponible_no_avisa(n):
    r = n.entregar(1, {"Primera": 50})
    assert r.status_code == 201 and r.json()["advertencias"] == [] and n.saldo("Primera", "Camión") == 0


# ---------- datos inválidos ----------

def test_producto_repetido_en_la_entrega(n):
    r = n.c.post(URL, headers=n.h, json={"pedido_id": 1, "lineas": [
        {"producto_id": n.productos["Primera"], "cantidad_bolsas": 1}] * 2})
    assert r.status_code == 422 and "repetidos" in r.json()["error"]["details"][0]["mensaje"]


@pytest.mark.parametrize("linea", [
    {"cantidad_bolsas": 1},
    {"producto_id": 1, "cantidad_bolsas": 0},
    {"producto_id": 1, "cantidad_bolsas": -3},
    {"producto_id": 1, "cantidad_bolsas": 2.5},
    {"producto_id": 1, "cantidad_bolsas": 1_000_001},
    {"producto_id": 1, "cantidad_bolsas": 1, "precio_venta_unitario": 0},
    {"producto_id": 1, "cantidad_bolsas": 1, "precio_venta_unitario": -1},
    {"producto_id": 1, "cantidad_bolsas": 1, "precio_venta_unitario": 100.123},
    {"producto_id": 1, "cantidad_bolsas": 1, "descuento": 5},
])
def test_lineas_invalidas(n, linea):
    r = n.c.post(URL, json={"pedido_id": 1, "lineas": [linea]}, headers=n.h)
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


@pytest.mark.parametrize("extra", [
    {"lineas": []},
    {"fecha": (hoy_colombia() + timedelta(days=1)).isoformat()},
    {"fecha": "ayer"},
    {"recibido_por": "r" * 121},
    {"observaciones": "o" * 501},
    {"confirmar_saldo_negativo": "quizas"},
    {"pedido_id": 0},
    {"campo_inventado": 1},
])
def test_cabecera_invalida(n, extra):
    cuerpo = {"pedido_id": 1, "lineas": [{"producto_id": n.productos["Primera"], "cantidad_bolsas": 1}], **extra}
    r = n.c.post(URL, json=cuerpo, headers=n.h)
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


def test_cuerpo_vacio(n):
    assert n.c.post(URL, json={}, headers=n.h).status_code == 422


def test_sin_ubicacion_camion_no_guarda_nada(n, sesiones):
    with sesiones() as db:
        db.query(Ubicacion).filter(Ubicacion.nombre == "Camión").delete()
        db.commit()
    antes = n.contar()
    r = n.entregar(1, {"Primera": 1})
    assert r.status_code == 500 and r.json()["error"]["code"] == "location_missing" and n.contar() == antes


# ---------- atomicidad ----------

def test_si_falla_a_mitad_no_queda_nada_guardado(n, monkeypatch):
    def falla_despues_de_un_movimiento(db, entrega, ubicacion_id):
        d = entrega.detalles[0]
        db.add(MovimientoInventario(producto_id=d.detalle_pedido.producto_id, ubicacion_id=ubicacion_id,
                                    cantidad=-d.cantidad_entregada, tipo="SALIDA_ENTREGA", detalle_entrega_id=d.id))
        db.flush()  # el movimiento ya está en la transacción...
        raise RuntimeError("falla simulada")  # ...y entonces todo se cae

    monkeypatch.setattr(servicio, "_crear_movimientos", falla_despues_de_un_movimiento)
    antes = n.contar()
    r = n.entregar(1, {"Primera": 10, "Extra": 5}, llave=LLAVE)
    assert r.status_code == 500 and r.json()["error"]["code"] == "internal_error"
    assert n.contar() == antes and n.saldo("Primera", "Camión") == 50
    assert n.c.get("/api/v1/pedidos/1", headers=n.h).json()["entregas"] == []


def test_tras_una_falla_la_misma_clave_se_puede_reintentar(n, monkeypatch):
    original = servicio._crear_movimientos
    monkeypatch.setattr(servicio, "_crear_movimientos", lambda *a: (_ for _ in ()).throw(RuntimeError("x")))
    assert n.entregar(1, {"Primera": 10}, llave=LLAVE).status_code == 500
    monkeypatch.setattr(servicio, "_crear_movimientos", original)
    r = n.entregar(1, {"Primera": 10}, llave=LLAVE)  # la falla no "quemó" la clave
    assert r.status_code == 201 and n.saldo("Primera", "Camión") == 40


# ---------- idempotencia ----------

def test_la_misma_clave_no_duplica_la_entrega(n):
    primera = n.entregar(1, {"Primera": 10}, llave=LLAVE)
    antes = n.contar()
    segunda = n.entregar(1, {"Primera": 10}, llave=LLAVE)
    assert primera.status_code == 201 and "idempotent-replayed" not in primera.headers
    assert segunda.status_code == 200 and segunda.headers["idempotent-replayed"] == "true"
    assert segunda.json()["id"] == primera.json()["id"] and segunda.json()["total_bolsas"] == 10
    assert n.contar() == antes and n.saldo("Primera", "Camión") == 40  # se descontó UNA sola vez


def test_la_repeticion_devuelve_el_estado_actual_del_pedido(n):
    n.entregar(1, {"Primera": 10}, llave=LLAVE)
    n.entregar(1, {"Primera": 5})  # otra entrega distinta, sin clave
    replica = n.entregar(1, {"Primera": 10}, llave=LLAVE).json()
    assert {d["producto"]: d for d in replica["pedido"]["detalles"]}["Primera"]["cantidad_entregada"] == 15


def test_claves_distintas_son_entregas_distintas(n):
    assert n.entregar(1, {"Primera": 10}, llave=LLAVE).status_code == 201
    assert n.entregar(1, {"Primera": 10}, llave="entrega-0002-bbbb").status_code == 201
    assert n.saldo("Primera", "Camión") == 30


def test_sin_clave_no_hay_proteccion(n):
    assert n.entregar(1, {"Primera": 10}).status_code == 201
    assert n.entregar(1, {"Primera": 10}).status_code == 201
    assert n.saldo("Primera", "Camión") == 30


def test_clave_vacia_equivale_a_no_enviarla(n):
    n.c.post(URL, headers={**n.h, "Idempotency-Key": "   "}, json={"pedido_id": 1, "lineas": [
        {"producto_id": n.productos["Primera"], "cantidad_bolsas": 1}]})
    assert n.contar()[0] == 1


def test_la_misma_clave_en_otro_pedido_es_un_error(n):
    n.pedir("B", lineas={"Primera": (5, 20000)})
    n.entregar(1, {"Primera": 10}, llave=LLAVE)
    antes = n.contar()
    r = n.entregar(2, {"Primera": 5}, llave=LLAVE)
    assert r.status_code == 409 and r.json()["error"]["code"] == "idempotency_key_reused"
    assert n.contar() == antes


@pytest.mark.parametrize("llave", ["corta", "con espacios no vale", "x" * 65, "clave$con$simbolos", "a;b;c;d;e;f;g;h"])
def test_clave_con_formato_invalido(n, llave):
    antes = n.contar()
    r = n.c.post(URL, headers={**n.h, "Idempotency-Key": llave}, json={"pedido_id": 1, "lineas": [
        {"producto_id": n.productos["Primera"], "cantidad_bolsas": 1}]})
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_idempotency_key" and n.contar() == antes


def test_dos_peticiones_simultaneas_con_la_misma_clave_solo_crean_una(n, monkeypatch):
    """La segunda petición no ve a la primera al comprobar, pero la restricción única de la base la detiene."""
    n.entregar(1, {"Primera": 10}, llave=LLAVE)
    antes = n.contar()
    original = servicio._por_clave
    llamadas = []

    def ciega_la_primera_vez(db, clave):
        llamadas.append(clave)
        return None if len(llamadas) == 1 else original(db, clave)

    monkeypatch.setattr(servicio, "_por_clave", ciega_la_primera_vez)
    r = n.entregar(1, {"Primera": 10}, llave=LLAVE)
    assert r.status_code == 200 and r.headers["idempotent-replayed"] == "true"
    assert n.contar() == antes and n.saldo("Primera", "Camión") == 40


# ---------- CORS ----------

def test_cors_permite_la_cabecera_idempotency_key(n):
    r = n.c.options(URL, headers={
        "Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization,content-type,idempotency-key"})
    assert r.status_code == 200 and "idempotency-key" in r.headers["access-control-allow-headers"].lower()


# ---------- consultar ----------

def test_obtener_entrega(n):
    n.entregar(1, {"Primera": 30}, recibido_por="Marta")
    r = n.c.get(f"{URL}/1", headers=n.h)
    assert r.status_code == 200
    e = r.json()
    assert e["recibido_por"] == "Marta" and e["detalles"][0]["producto"] == "Primera" and e["advertencias"] == []
    assert {d["producto"]: d for d in e["pedido"]["detalles"]}["Primera"]["cantidad_pendiente"] == 10


def test_obtener_inexistente_da_404(n):
    r = n.c.get(f"{URL}/999", headers=n.h)
    assert r.status_code == 404 and r.json()["error"]["code"] == "delivery_not_found"
    assert n.c.get(f"{URL}/abc", headers=n.h).status_code == 422


def _tres_entregas(n):
    hoy = hoy_colombia()
    n.pedir("B", lineas={"Primera": (10, 21000)})  # pedido 2, tienda B
    n.entregar(1, {"Primera": 10, "Extra": 5}, fecha=(hoy - timedelta(days=10)).isoformat())   # 1: 15 bolsas
    n.entregar(2, {"Primera": 4}, fecha=(hoy - timedelta(days=2)).isoformat())                  # 2: 4 bolsas
    n.entregar(1, {"Primera": 6}, fecha=hoy.isoformat())                                         # 3: 6 bolsas
    return hoy


def test_listar_ordenado_con_totales(n):
    _tres_entregas(n)
    r = n.c.get(URL, headers=n.h).json()
    assert [e["id"] for e in r["items"]] == [3, 2, 1] and r["total"] == 3
    primera = r["items"][2]
    assert (primera["pedido_id"], primera["tienda"], primera["lineas"], primera["total_bolsas"]) == (1, "Tienda A", 2, 15)
    assert primera["total_valor"] == 10 * 20000 + 5 * 26000


def test_listar_filtra(n):
    hoy = _tres_entregas(n)
    ids = lambda **p: [e["id"] for e in n.c.get(URL, params=p, headers=n.h).json()["items"]]
    assert ids(pedido_id=1) == [3, 1] and ids(tienda_id=n.tiendas["B"]) == [2]
    assert ids(desde=(hoy - timedelta(days=5)).isoformat()) == [3, 2]
    assert ids(hasta=(hoy - timedelta(days=5)).isoformat()) == [1]
    dia = (hoy - timedelta(days=2)).isoformat()
    assert ids(desde=dia, hasta=dia) == [2]


def test_listar_pagina(n):
    _tres_entregas(n)
    r = n.c.get(URL, params={"limit": 1, "offset": 1}, headers=n.h).json()
    assert [e["id"] for e in r["items"]] == [2] and r["total"] == 3


@pytest.mark.parametrize("params", [
    {"desde": "2026-12-31", "hasta": "2026-01-01"}, {"desde": "hoy"}, {"limit": 0}, {"limit": 201}, {"offset": -1}, {"pedido_id": 0},
])
def test_listar_con_parametros_invalidos(n, params):
    assert n.c.get(URL, params=params, headers=n.h).status_code == 422
