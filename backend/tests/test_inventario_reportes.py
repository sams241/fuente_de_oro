from datetime import datetime, timedelta

import pytest
from sqlalchemy import select, update

from app.models import MovimientoInventario
from app.tiempo import hoy_colombia

EXIST = "/api/v1/inventario/existencias"
NEG = "/api/v1/inventario/saldos-negativos"
MOV = "/api/v1/inventario/movimientos"
VENTAS = "/api/v1/reportes/ventas"


@pytest.mark.parametrize("ruta", [EXIST, NEG, MOV, VENTAS])
def test_todas_las_rutas_exigen_sesion(auth_client, ruta):
    r = auth_client.get(ruta)
    assert r.status_code == 401 and r.json()["error"]["code"] == "not_authenticated"


@pytest.mark.parametrize("ruta", [EXIST, NEG, MOV, VENTAS])
@pytest.mark.parametrize("metodo", ["post", "put", "patch", "delete"])
def test_son_solo_de_lectura(negocio, ruta, metodo):
    assert getattr(negocio.c, metodo)(ruta, headers=negocio.h).status_code == 405


# ---------- existencias ----------

def _por_nombre(respuesta):
    return {i["producto"]: i for i in respuesta["items"]}


def _saldos(item):
    return {u["ubicacion"]: u["bolsas"] for u in item["por_ubicacion"]}


def test_existencias_sin_movimientos(negocio):
    r = negocio.c.get(EXIST, headers=negocio.h).json()
    assert [i["producto"] for i in r["items"]] == ["Extra", "Pica", "Primera", "Segunda"]  # por nombre
    assert all(i["total"] == 0 and i["activo"] for i in r["items"])
    assert r["total_general"] == 0 and [(t["ubicacion"], t["bolsas"]) for t in r["totales_por_ubicacion"]] == [("Bodega", 0), ("Camión", 0)]


def test_existencias_por_producto_y_ubicacion(negocio):
    negocio.cargar_camion()  # Bodega: Primera 50, Extra 30, Segunda 80 | Camión: Primera 50, Extra 30
    r = negocio.c.get(EXIST, headers=negocio.h).json()
    p = _por_nombre(r)
    assert _saldos(p["Primera"]) == {"Bodega": 50, "Camión": 50} and p["Primera"]["total"] == 100
    assert _saldos(p["Extra"]) == {"Bodega": 30, "Camión": 30} and p["Extra"]["total"] == 60
    assert _saldos(p["Segunda"]) == {"Bodega": 80, "Camión": 0} and p["Segunda"]["total"] == 80
    assert p["Pica"]["total"] == 0
    assert {t["ubicacion"]: t["bolsas"] for t in r["totales_por_ubicacion"]} == {"Bodega": 160, "Camión": 80}
    assert r["total_general"] == 240


def test_las_existencias_reflejan_las_entregas(negocio):
    negocio.cargar_camion()
    negocio.pedir(lineas={"Primera": (40, 20000)})
    negocio.entregar(1, {"Primera": 30})
    p = _por_nombre(negocio.c.get(EXIST, headers=negocio.h).json())
    assert _saldos(p["Primera"]) == {"Bodega": 50, "Camión": 20} and p["Primera"]["total"] == 70


def test_un_producto_inactivo_sin_saldo_se_oculta_pero_con_saldo_se_muestra(negocio):
    negocio.cargar_camion()
    negocio.c.patch(f"/api/v1/productos/{negocio.productos['Pica']}", json={"activo": False}, headers=negocio.h)    # sin saldo
    negocio.c.patch(f"/api/v1/productos/{negocio.productos['Primera']}", json={"activo": False}, headers=negocio.h)  # con saldo
    p = _por_nombre(negocio.c.get(EXIST, headers=negocio.h).json())
    assert "Pica" not in p
    assert p["Primera"]["activo"] is False and p["Primera"]["total"] == 100


# ---------- saldos negativos ----------

def test_saldos_negativos(negocio):
    negocio.cargar_camion()
    assert negocio.c.get(NEG, headers=negocio.h).json() == []
    negocio.pedir(lineas={"Primera": (60, 20000)})
    negocio.entregar(1, {"Primera": 60}, confirmar_saldo_negativo=True)  # el camión tenía 50
    r = negocio.c.get(NEG, headers=negocio.h).json()
    assert r == [{"producto_id": negocio.productos["Primera"], "producto": "Primera",
                  "ubicacion_id": negocio.camion, "ubicacion": "Camión", "bolsas": -10}]
    assert _por_nombre(negocio.c.get(EXIST, headers=negocio.h).json())["Primera"]["total"] == 40  # 50 en bodega - 10


# ---------- historial de movimientos ----------

def test_movimientos_con_su_documento_de_origen(negocio):
    negocio.cargar_camion()  # compra 1 (3 líneas) + traslado 1 (2 líneas) = 3 + 4 movimientos
    negocio.pedir(lineas={"Primera": (40, 20000)})
    negocio.entregar(1, {"Primera": 10})
    r = negocio.c.get(MOV, headers=negocio.h).json()
    assert r["total"] == 8 and r["saldo_actual"] is None
    por_tipo = {}
    for m in r["items"]:
        por_tipo.setdefault(m["tipo"], []).append(m)
    assert len(por_tipo["ENTRADA_COMPRA"]) == 3 and {m["documento"]["tipo"] for m in por_tipo["ENTRADA_COMPRA"]} == {"compra"}
    assert len(por_tipo["TRASLADO_SALIDA"]) == 2 and len(por_tipo["TRASLADO_ENTRADA"]) == 2
    assert {(m["documento"]["tipo"], m["documento"]["id"]) for m in por_tipo["TRASLADO_SALIDA"]} == {("traslado", 1)}
    [entrega] = por_tipo["SALIDA_ENTREGA"]
    assert entrega["documento"] == {"tipo": "entrega", "id": 1} and entrega["cantidad"] == -10 and entrega["ubicacion"] == "Camión"
    assert r["items"][0]["tipo"] == "SALIDA_ENTREGA"  # el más reciente primero
    assert r["items"][0]["fecha_hora"].endswith("Z")


def test_movimientos_filtran_por_producto_ubicacion_y_tipo(negocio):
    negocio.cargar_camion()
    primera = negocio.productos["Primera"]
    ids = lambda **p: len(negocio.c.get(MOV, params=p, headers=negocio.h).json()["items"])
    assert ids(producto_id=primera) == 3        # compra + salida de bodega + entrada al camión
    assert ids(producto_id=primera, ubicacion_id=negocio.camion) == 1
    assert ids(tipo="ENTRADA_COMPRA") == 3 and ids(tipo="TRASLADO_SALIDA") == 2
    assert ids(producto_id=negocio.productos["Pica"]) == 0


def test_saldo_actual_solo_con_producto_y_ubicacion(negocio):
    negocio.cargar_camion()
    primera = negocio.productos["Primera"]
    r = negocio.c.get(MOV, params={"producto_id": primera, "ubicacion_id": negocio.bodega}, headers=negocio.h).json()
    assert r["saldo_actual"] == 50 and [m["cantidad"] for m in r["items"]] == [-50, 100]
    assert negocio.c.get(MOV, params={"producto_id": primera}, headers=negocio.h).json()["saldo_actual"] is None


def test_movimientos_paginan(negocio):
    negocio.cargar_camion()
    r = negocio.c.get(MOV, params={"limit": 3, "offset": 2}, headers=negocio.h).json()
    assert len(r["items"]) == 3 and r["total"] == 7 and (r["limit"], r["offset"]) == (3, 2)


def test_el_dia_se_corta_a_medianoche_de_colombia_no_de_utc(negocio, sesiones):
    negocio.cargar_camion()
    # 04:59:59 UTC = 23:59:59 del 9 de marzo en Colombia | 05:00:00 UTC = 00:00:00 del 10 de marzo
    with sesiones() as db:
        ids = list(db.scalars(select(MovimientoInventario.id).order_by(MovimientoInventario.id)))
        db.execute(update(MovimientoInventario).where(MovimientoInventario.id == ids[0]).values(fecha_hora=datetime(2026, 3, 10, 4, 59, 59)))
        db.execute(update(MovimientoInventario).where(MovimientoInventario.id == ids[1]).values(fecha_hora=datetime(2026, 3, 10, 5, 0, 0)))
        db.commit()
    dia = lambda d: {m["id"]: m for m in negocio.c.get(MOV, params={"desde": d, "hasta": d}, headers=negocio.h).json()["items"]}
    nueve, diez = dia("2026-03-09"), dia("2026-03-10")
    assert list(nueve) == [ids[0]] and nueve[ids[0]]["fecha"] == "2026-03-09"
    assert list(diez) == [ids[1]] and diez[ids[1]]["fecha"] == "2026-03-10"
    rango = negocio.c.get(MOV, params={"desde": "2026-03-09", "hasta": "2026-03-10"}, headers=negocio.h).json()
    assert rango["total"] == 2


@pytest.mark.parametrize("params", [
    {"tipo": "REGALO"}, {"desde": "2026-12-31", "hasta": "2026-01-01"}, {"desde": "hoy"}, {"limit": 0}, {"limit": 201},
    {"offset": -1}, {"producto_id": 0}, {"ubicacion_id": 0},
])
def test_movimientos_con_parametros_invalidos(negocio, params):
    assert negocio.c.get(MOV, params=params, headers=negocio.h).status_code == 422


# ---------- ventas ----------

@pytest.fixture
def ventas(negocio):
    """Pedido 1 (tienda A): Primera 40 a $20.000 y Extra 20 a $26.000. Pedido 2 (tienda B): Primera 10 a $21.000.
    e1 (hace 40 días, tienda A): Primera 10 a 20.000.            -> $200.000
    e2 (hoy, tienda A): Primera 10 a 20.000 y Extra 5 a 25.000.   -> $200.000 + $125.000
    e3 (hoy, tienda B): Primera 4 a 22.000 (acordado 21.000).     -> $88.000"""
    negocio.cargar_camion()
    negocio.pedir("A", lineas={"Primera": (40, 20000), "Extra": (20, 26000)})
    negocio.pedir("B", lineas={"Primera": (10, 21000)})
    hoy = hoy_colombia()
    assert negocio.entregar(1, {"Primera": 10}, fecha=(hoy - timedelta(days=40)).isoformat()).status_code == 201
    assert negocio.entregar(1, {"Primera": 10, "Extra": (5, 25000)}, fecha=hoy.isoformat()).status_code == 201
    assert negocio.entregar(2, {"Primera": (4, 22000)}, fecha=hoy.isoformat()).status_code == 201
    negocio.hoy = hoy
    negocio.amplio = {"desde": (hoy - timedelta(days=45)).isoformat(), "hasta": hoy.isoformat()}
    return negocio


def test_ventas_por_defecto_es_lo_que_va_del_mes(ventas):
    r = ventas.c.get(VENTAS, headers=ventas.h).json()
    assert r["hasta"] == ventas.hoy.isoformat() and r["desde"] == ventas.hoy.replace(day=1).isoformat()
    assert (r["entregas"], r["total_bolsas"], r["total_valor"]) == (2, 19, 413000)  # e1 queda fuera: es de otro mes
    assert r["agrupar_por"] == "dia" and len(r["filas"]) == 1


def test_ventas_usan_el_precio_real_no_el_acordado(ventas):
    r = ventas.c.get(VENTAS, params={"agrupar_por": "tienda", **ventas.amplio}, headers=ventas.h).json()
    b = {f["etiqueta"]: f for f in r["filas"]}["Tienda B"]
    assert (b["bolsas"], b["valor"], b["precio_promedio"]) == (4, 88000, 22000)  # 4 x 22.000, no 4 x 21.000


def test_ventas_por_producto(ventas):
    r = ventas.c.get(VENTAS, params={"agrupar_por": "producto", **ventas.amplio}, headers=ventas.h).json()
    assert (r["entregas"], r["total_bolsas"], r["total_valor"]) == (3, 29, 613000)
    primera, extra = r["filas"]  # ordenado por valor, el mayor primero
    assert (primera["etiqueta"], primera["id"], primera["bolsas"], primera["valor"]) == ("Primera", ventas.productos["Primera"], 24, 488000)
    assert primera["precio_promedio"] == 20333.33
    assert (extra["etiqueta"], extra["bolsas"], extra["valor"], extra["precio_promedio"]) == ("Extra", 5, 125000, 25000)


def test_ventas_por_tienda(ventas):
    r = ventas.c.get(VENTAS, params={"agrupar_por": "tienda", **ventas.amplio}, headers=ventas.h).json()
    assert [(f["etiqueta"], f["bolsas"], f["valor"]) for f in r["filas"]] == [("Tienda A", 25, 525000), ("Tienda B", 4, 88000)]
    assert r["filas"][0]["id"] == ventas.tiendas["A"]


def test_ventas_por_dia_en_orden_cronologico(ventas):
    r = ventas.c.get(VENTAS, params={"agrupar_por": "dia", **ventas.amplio}, headers=ventas.h).json()
    assert [(f["etiqueta"], f["bolsas"], f["valor"]) for f in r["filas"]] == [
        ((ventas.hoy - timedelta(days=40)).isoformat(), 10, 200000), (ventas.hoy.isoformat(), 19, 413000)]
    assert all(f["id"] is None for f in r["filas"])


def test_ventas_por_mes(ventas):
    r = ventas.c.get(VENTAS, params={"agrupar_por": "mes", **ventas.amplio}, headers=ventas.h).json()
    assert [(f["etiqueta"], f["bolsas"], f["valor"]) for f in r["filas"]] == [
        ((ventas.hoy - timedelta(days=40)).strftime("%Y-%m"), 10, 200000), (ventas.hoy.strftime("%Y-%m"), 19, 413000)]


def test_ventas_filtran_por_tienda_y_producto(ventas):
    r = ventas.c.get(VENTAS, params={"tienda_id": ventas.tiendas["A"], "producto_id": ventas.productos["Extra"], **ventas.amplio}, headers=ventas.h).json()
    assert (r["entregas"], r["total_bolsas"], r["total_valor"]) == (1, 5, 125000)


def test_ventas_rango_inclusivo(ventas):
    dia = (ventas.hoy - timedelta(days=40)).isoformat()
    r = ventas.c.get(VENTAS, params={"desde": dia, "hasta": dia}, headers=ventas.h).json()
    assert (r["entregas"], r["total_valor"]) == (1, 200000)


def test_ventas_sin_resultados(ventas):
    r = ventas.c.get(VENTAS, params={"desde": "2020-01-01", "hasta": "2020-01-31"}, headers=ventas.h).json()
    assert (r["entregas"], r["total_bolsas"], r["total_valor"], r["filas"]) == (0, 0, 0, [])


def test_ventas_sin_entregas_no_cuentan_pedidos_ni_compras(negocio):
    negocio.cargar_camion()
    negocio.pedir(lineas={"Primera": (40, 20000)})  # pedido sin entregas: no es venta
    r = negocio.c.get(VENTAS, headers=negocio.h).json()
    assert (r["entregas"], r["total_valor"]) == (0, 0)


@pytest.mark.parametrize("params", [
    {"desde": "2026-12-31", "hasta": "2026-01-01"}, {"desde": "hoy"}, {"agrupar_por": "semana"}, {"tienda_id": 0}, {"producto_id": 0},
])
def test_ventas_con_parametros_invalidos(negocio, params):
    assert negocio.c.get(VENTAS, params=params, headers=negocio.h).status_code == 422
