from datetime import datetime, time, timedelta
from types import SimpleNamespace

import pytest
from sqlalchemy import func, select

from app.models import DetalleTraslado, MovimientoInventario, Traslado, Ubicacion
from app.services import traslados as servicio_traslados
from app.tiempo import hoy_colombia

URL = "/api/v1/traslados"


@pytest.fixture
def mundo(auth_client, admin_headers, sesiones):
    """Ubicaciones, 4 productos y una compra que deja en Bodega: Primera 100, Extra 60, Segunda 80 (Pica: nada)."""
    with sesiones() as db:
        db.add_all([Ubicacion(nombre="Bodega"), Ubicacion(nombre="Camión")])
        db.commit()
        ubic = {u.nombre: u.id for u in db.scalars(select(Ubicacion))}
    productos = {}
    for nombre in ["Pica", "Segunda", "Primera", "Extra"]:
        productos[nombre] = auth_client.post("/api/v1/productos", json={"nombre": nombre}, headers=admin_headers).json()["id"]
    proveedor_id = auth_client.post("/api/v1/proveedores", json={"nombre": "Proveedor A"}, headers=admin_headers).json()["id"]
    r = auth_client.post("/api/v1/compras", headers=admin_headers, json={
        "proveedor_id": proveedor_id,
        "lineas": [{"producto_id": productos[n], "cantidad_bolsas": c, "precio_compra_unitario": 1000}
                   for n, c in [("Primera", 100), ("Extra", 60), ("Segunda", 80)]]})
    assert r.status_code == 201
    return SimpleNamespace(productos=productos, bodega=ubic["Bodega"], camion=ubic["Camión"])


def linea(mundo, nombre="Primera", cantidad=30):
    return {"producto_id": mundo.productos[nombre], "cantidad_bolsas": cantidad}


def trasladar(client, headers, mundo, lineas=None, **extra):
    cuerpo = {"lineas": lineas if lineas is not None else [linea(mundo)], **extra}
    return client.post(URL, json=cuerpo, headers=headers)


def saldo(sesiones, producto_id, ubicacion_id):
    with sesiones() as db:
        return int(db.scalar(
            select(func.coalesce(func.sum(MovimientoInventario.cantidad), 0))
            .where(MovimientoInventario.producto_id == producto_id, MovimientoInventario.ubicacion_id == ubicacion_id)))


def total(sesiones, producto_id):
    with sesiones() as db:
        return int(db.scalar(select(func.sum(MovimientoInventario.cantidad)).where(MovimientoInventario.producto_id == producto_id)))


def contar(sesiones):
    with sesiones() as db:
        return tuple(db.scalar(select(func.count()).select_from(m)) for m in (Traslado, DetalleTraslado, MovimientoInventario))


# ---------- protección, inmutabilidad y ubicaciones ----------

@pytest.mark.parametrize("metodo,ruta", [("get", URL), ("post", URL), ("get", f"{URL}/1"), ("get", "/api/v1/ubicaciones")])
def test_todas_las_rutas_exigen_sesion(auth_client, metodo, ruta):
    r = getattr(auth_client, metodo)(ruta)
    assert r.status_code == 401 and r.json()["error"]["code"] == "not_authenticated"


@pytest.mark.parametrize("metodo", ["patch", "put", "delete"])
def test_un_traslado_no_se_edita_ni_se_borra(auth_client, admin_headers, mundo, metodo):
    trasladar(auth_client, admin_headers, mundo)
    assert getattr(auth_client, metodo)(f"{URL}/1", headers=admin_headers).status_code == 405


def test_listar_ubicaciones(auth_client, admin_headers, mundo):
    r = auth_client.get("/api/v1/ubicaciones", headers=admin_headers)
    assert r.status_code == 200
    assert [u["nombre"] for u in r.json()] == ["Bodega", "Camión"]


# ---------- registrar: el caso normal ----------

def test_traslado_por_defecto_va_de_bodega_a_camion(auth_client, admin_headers, mundo, sesiones):
    antes = contar(sesiones)
    r = trasladar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 30), linea(mundo, "Extra", 10)],
                  observaciones="Carga de la mañana")
    assert r.status_code == 201
    t = r.json()
    assert t["origen"]["nombre"] == "Bodega" and t["destino"]["nombre"] == "Camión"
    assert t["total_bolsas"] == 40 and t["advertencias"] == [] and t["observaciones"] == "Carga de la mañana"
    assert [(d["producto"], d["cantidad_bolsas"]) for d in t["detalles"]] == [("Primera", 30), ("Extra", 10)]
    assert t["creado_en"].endswith("Z")

    # 1 traslado, 2 líneas y 4 movimientos (2 por línea)
    despues = contar(sesiones)
    assert tuple(b - a for a, b in zip(antes, despues)) == (1, 2, 4)

    primera, extra = mundo.productos["Primera"], mundo.productos["Extra"]
    assert (saldo(sesiones, primera, mundo.bodega), saldo(sesiones, primera, mundo.camion)) == (70, 30)
    assert (saldo(sesiones, extra, mundo.bodega), saldo(sesiones, extra, mundo.camion)) == (50, 10)


def test_el_total_no_cambia_solo_la_ubicacion(auth_client, admin_headers, mundo, sesiones):
    primera = mundo.productos["Primera"]
    trasladar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 30)])
    trasladar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 20)])
    assert total(sesiones, primera) == 100
    assert saldo(sesiones, primera, mundo.camion) == 50


def test_cada_linea_genera_una_salida_y_una_entrada_enlazadas(auth_client, admin_headers, mundo, sesiones):
    trasladar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 30)])
    with sesiones() as db:
        filas = db.execute(
            select(MovimientoInventario.tipo, MovimientoInventario.ubicacion_id, MovimientoInventario.cantidad,
                   MovimientoInventario.detalle_traslado_id)
            .where(MovimientoInventario.detalle_traslado_id.is_not(None)).order_by(MovimientoInventario.id)).all()
    assert [(f[0], f[1], f[2]) for f in filas] == [
        ("TRASLADO_SALIDA", mundo.bodega, -30), ("TRASLADO_ENTRADA", mundo.camion, 30)]
    assert filas[0][3] == filas[1][3]


def test_trasladar_justo_lo_disponible_no_avisa(auth_client, admin_headers, mundo, sesiones):
    r = trasladar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 100)])
    assert r.status_code == 201 and r.json()["advertencias"] == []
    assert saldo(sesiones, mundo.productos["Primera"], mundo.bodega) == 0


def test_un_producto_no_afecta_a_los_otros(auth_client, admin_headers, mundo, sesiones):
    trasladar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 30)])
    assert saldo(sesiones, mundo.productos["Extra"], mundo.bodega) == 60
    assert saldo(sesiones, mundo.productos["Segunda"], mundo.bodega) == 80


def test_se_puede_devolver_del_camion_a_la_bodega(auth_client, admin_headers, mundo, sesiones):
    primera = mundo.productos["Primera"]
    trasladar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 30)])
    r = trasladar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 10)],
                  ubicacion_origen_id=mundo.camion, ubicacion_destino_id=mundo.bodega)
    assert r.status_code == 201 and r.json()["origen"]["nombre"] == "Camión"
    assert (saldo(sesiones, primera, mundo.bodega), saldo(sesiones, primera, mundo.camion)) == (80, 20)


def test_la_devolucion_tambien_valida_el_saldo_del_origen(auth_client, admin_headers, mundo):
    r = trasladar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 5)],
                  ubicacion_origen_id=mundo.camion, ubicacion_destino_id=mundo.bodega)
    assert r.status_code == 409
    assert r.json()["error"]["details"][0]["disponible"] == 0


# ---------- fechas ----------

def test_sin_fecha_usa_hoy_en_colombia(auth_client, admin_headers, mundo):
    assert trasladar(auth_client, admin_headers, mundo).json()["fecha"] == hoy_colombia().isoformat()


def test_traslado_de_otro_dia_registra_ambos_movimientos_a_mediodia_de_colombia(auth_client, admin_headers, mundo, sesiones):
    fecha = hoy_colombia() - timedelta(days=3)
    assert trasladar(auth_client, admin_headers, mundo, fecha=fecha.isoformat()).status_code == 201
    with sesiones() as db:
        momentos = set(db.scalars(select(MovimientoInventario.fecha_hora).where(MovimientoInventario.detalle_traslado_id.is_not(None))))
    assert momentos == {datetime.combine(fecha, time(17, 0))}  # 12:00 en UTC-5 = 17:00 UTC


# ---------- regla de saldo negativo ----------

def test_saldo_insuficiente_avisa_y_no_guarda_nada(auth_client, admin_headers, mundo, sesiones):
    antes = contar(sesiones)
    r = trasladar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 130)])
    assert r.status_code == 409
    e = r.json()["error"]
    assert e["code"] == "insufficient_stock" and "confirmar_saldo_negativo" in e["message"]
    assert e["details"] == [{"linea": 1, "producto_id": mundo.productos["Primera"], "producto": "Primera",
                             "disponible": 100, "solicitado": 130, "saldo_resultante": -30}]
    assert contar(sesiones) == antes


def test_el_aviso_solo_lista_las_lineas_con_problema_y_no_guarda_las_buenas(auth_client, admin_headers, mundo, sesiones):
    antes = contar(sesiones)
    r = trasladar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 30), linea(mundo, "Extra", 61)])
    assert r.status_code == 409
    assert [(d["linea"], d["producto"]) for d in r.json()["error"]["details"]] == [(2, "Extra")]
    assert contar(sesiones) == antes  # la línea de Primera tampoco se guardó


def test_producto_sin_movimientos_tiene_disponible_cero(auth_client, admin_headers, mundo):
    r = trasladar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Pica", 1)])
    assert r.status_code == 409 and r.json()["error"]["details"][0]["disponible"] == 0


def test_confirmando_se_registra_con_saldo_negativo_y_devuelve_advertencias(auth_client, admin_headers, mundo, sesiones):
    r = trasladar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 130), linea(mundo, "Extra", 10)],
                  confirmar_saldo_negativo=True)
    assert r.status_code == 201
    assert r.json()["advertencias"] == [{"linea": 1, "producto_id": mundo.productos["Primera"], "producto": "Primera",
                                         "disponible": 100, "solicitado": 130, "saldo_resultante": -30}]
    assert saldo(sesiones, mundo.productos["Primera"], mundo.bodega) == -30
    assert saldo(sesiones, mundo.productos["Primera"], mundo.camion) == 130


def test_confirmar_sin_necesidad_no_agrega_advertencias(auth_client, admin_headers, mundo):
    r = trasladar(auth_client, admin_headers, mundo, confirmar_saldo_negativo=True)
    assert r.status_code == 201 and r.json()["advertencias"] == []


def test_un_saldo_ya_negativo_sigue_avisando(auth_client, admin_headers, mundo):
    trasladar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 130)], confirmar_saldo_negativo=True)
    r = trasladar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 1)])
    assert r.status_code == 409 and r.json()["error"]["details"][0]["disponible"] == -30


# ---------- ubicaciones y productos inválidos ----------

def test_origen_y_destino_iguales_en_el_cuerpo(auth_client, admin_headers, mundo):
    r = trasladar(auth_client, admin_headers, mundo, ubicacion_origen_id=mundo.bodega, ubicacion_destino_id=mundo.bodega)
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


def test_destino_igual_al_origen_por_defecto(auth_client, admin_headers, mundo):
    r = trasladar(auth_client, admin_headers, mundo, ubicacion_destino_id=mundo.bodega)  # origen por defecto = Bodega
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_location"


@pytest.mark.parametrize("campo", ["ubicacion_origen_id", "ubicacion_destino_id"])
def test_ubicacion_inexistente(auth_client, admin_headers, mundo, sesiones, campo):
    antes = contar(sesiones)
    r = trasladar(auth_client, admin_headers, mundo, **{campo: 999})
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_location"
    assert contar(sesiones) == antes


def test_productos_inexistente_o_inactivo_se_reportan_por_linea(auth_client, admin_headers, mundo, sesiones):
    auth_client.patch(f"/api/v1/productos/{mundo.productos['Extra']}", json={"activo": False}, headers=admin_headers)
    antes = contar(sesiones)
    r = trasladar(auth_client, admin_headers, mundo,
                  lineas=[linea(mundo, "Primera"), linea(mundo, "Extra"), {"producto_id": 999, "cantidad_bolsas": 1}])
    assert r.status_code == 422
    e = r.json()["error"]
    assert e["code"] == "invalid_products"
    assert [(d["linea"], d["mensaje"]) for d in e["details"]] == [(2, "El producto está inactivo."), (3, "El producto no existe.")]
    assert contar(sesiones) == antes


def test_producto_repetido_en_el_mismo_traslado(auth_client, admin_headers, mundo):
    r = trasladar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 5), linea(mundo, "Primera", 5)])
    assert r.status_code == 422 and "repetidos" in r.json()["error"]["details"][0]["mensaje"]


@pytest.mark.parametrize("lineas", [
    [],
    [{"producto_id": 1, "cantidad_bolsas": 0}],
    [{"producto_id": 1, "cantidad_bolsas": -5}],
    [{"producto_id": 1, "cantidad_bolsas": 2.5}],
    [{"producto_id": 1, "cantidad_bolsas": 1_000_001}],
    [{"producto_id": 0, "cantidad_bolsas": 1}],
    [{"cantidad_bolsas": 1}],
    [{"producto_id": 1, "cantidad_bolsas": 1, "precio": 5}],
    [{"producto_id": 1, "cantidad_bolsas": 1}] * 51,
])
def test_lineas_invalidas(auth_client, admin_headers, sesiones, lineas):
    r = auth_client.post(URL, json={"lineas": lineas}, headers=admin_headers)
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


@pytest.mark.parametrize("extra", [
    {"fecha": (hoy_colombia() + timedelta(days=1)).isoformat()},
    {"fecha": "ayer"},
    {"observaciones": "o" * 501},
    {"confirmar_saldo_negativo": "quizas"},
    {"ubicacion_origen_id": 0},
    {"campo_inventado": 1},
])
def test_cabecera_invalida(auth_client, admin_headers, mundo, extra):
    r = trasladar(auth_client, admin_headers, mundo, **extra)
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


def test_cuerpo_vacio(auth_client, admin_headers):
    assert auth_client.post(URL, json={}, headers=admin_headers).status_code == 422


def test_sin_ubicacion_camion_no_guarda_nada(auth_client, admin_headers, mundo, sesiones):
    with sesiones() as db:
        db.query(Ubicacion).filter(Ubicacion.nombre == "Camión").delete()
        db.commit()
    antes = contar(sesiones)
    r = trasladar(auth_client, admin_headers, mundo)
    assert r.status_code == 500 and r.json()["error"]["code"] == "location_missing"
    assert contar(sesiones) == antes


# ---------- atomicidad: todo o nada ----------

def test_si_falla_a_mitad_no_queda_nada_guardado(auth_client, admin_headers, mundo, sesiones, monkeypatch):
    primera = mundo.productos["Primera"]

    def falla_despues_de_la_salida(db, traslado):
        d = traslado.detalles[0]
        db.add(MovimientoInventario(producto_id=d.producto_id, ubicacion_id=traslado.origen.id, cantidad=-d.cantidad,
                                    tipo="TRASLADO_SALIDA", detalle_traslado_id=d.id))
        db.flush()  # la salida ya está escrita en la transacción...
        raise RuntimeError("falla simulada")  # ...pero la entrada nunca llega: se cae todo

    monkeypatch.setattr(servicio_traslados, "_crear_movimientos", falla_despues_de_la_salida)
    antes = contar(sesiones)
    r = trasladar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 30), linea(mundo, "Extra", 10)])
    assert r.status_code == 500 and r.json()["error"]["code"] == "internal_error"
    assert contar(sesiones) == antes
    assert (saldo(sesiones, primera, mundo.bodega), saldo(sesiones, primera, mundo.camion)) == (100, 0)  # sin mercancía "perdida"


def test_el_sistema_sigue_funcionando_despues_de_una_falla(auth_client, admin_headers, mundo, sesiones, monkeypatch):
    original = servicio_traslados._crear_movimientos
    monkeypatch.setattr(servicio_traslados, "_crear_movimientos", lambda *a: (_ for _ in ()).throw(RuntimeError("x")))
    assert trasladar(auth_client, admin_headers, mundo).status_code == 500
    monkeypatch.setattr(servicio_traslados, "_crear_movimientos", original)
    assert trasladar(auth_client, admin_headers, mundo).status_code == 201
    assert saldo(sesiones, mundo.productos["Primera"], mundo.camion) == 30


# ---------- consultar ----------

def test_obtener_traslado(auth_client, admin_headers, mundo):
    trasladar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Extra", 5)])
    r = auth_client.get(f"{URL}/1", headers=admin_headers)
    assert r.status_code == 200 and r.json()["detalles"][0]["producto"] == "Extra"
    assert r.json()["origen"]["nombre"] == "Bodega"


def test_obtener_inexistente_da_404(auth_client, admin_headers):
    r = auth_client.get(f"{URL}/999", headers=admin_headers)
    assert r.status_code == 404 and r.json()["error"]["code"] == "transfer_not_found"


def test_id_no_numerico(auth_client, admin_headers):
    assert auth_client.get(f"{URL}/abc", headers=admin_headers).status_code == 422


def _tres_traslados(client, headers, mundo):
    hoy = hoy_colombia()
    trasladar(client, headers, mundo, fecha=(hoy - timedelta(days=10)).isoformat(),
              lineas=[linea(mundo, "Primera", 20), linea(mundo, "Extra", 5)])      # id 1
    trasladar(client, headers, mundo, fecha=(hoy - timedelta(days=2)).isoformat(),
              lineas=[linea(mundo, "Segunda", 10)])                                  # id 2
    trasladar(client, headers, mundo, fecha=hoy.isoformat(), lineas=[linea(mundo, "Primera", 7)])  # id 3
    return hoy


def test_listar_ordenado_por_fecha_con_totales(auth_client, admin_headers, mundo):
    _tres_traslados(auth_client, admin_headers, mundo)
    r = auth_client.get(URL, headers=admin_headers).json()
    assert [t["id"] for t in r["items"]] == [3, 2, 1]
    assert (r["total"], r["limit"], r["offset"]) == (3, 50, 0)
    primero = r["items"][2]
    assert primero == {"id": 1, "fecha": primero["fecha"], "origen": "Bodega", "destino": "Camión", "lineas": 2, "total_bolsas": 25}


def test_listar_filtra_por_fechas(auth_client, admin_headers, mundo):
    hoy = _tres_traslados(auth_client, admin_headers, mundo)
    ids = lambda params: [t["id"] for t in auth_client.get(URL, params=params, headers=admin_headers).json()["items"]]
    assert ids({"desde": (hoy - timedelta(days=5)).isoformat()}) == [3, 2]
    assert ids({"hasta": (hoy - timedelta(days=5)).isoformat()}) == [1]
    dia = (hoy - timedelta(days=2)).isoformat()
    assert ids({"desde": dia, "hasta": dia}) == [2]  # inclusive en ambos extremos


def test_listar_pagina(auth_client, admin_headers, mundo):
    _tres_traslados(auth_client, admin_headers, mundo)
    r = auth_client.get(URL, params={"limit": 1, "offset": 1}, headers=admin_headers).json()
    assert [t["id"] for t in r["items"]] == [2] and r["total"] == 3


@pytest.mark.parametrize("params", [
    {"desde": "2026-12-31", "hasta": "2026-01-01"}, {"desde": "hoy"}, {"limit": 0}, {"limit": 201}, {"offset": -1},
])
def test_listar_con_parametros_invalidos(auth_client, admin_headers, params):
    assert auth_client.get(URL, params=params, headers=admin_headers).status_code == 422
