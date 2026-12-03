from datetime import datetime, time, timedelta, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy import func, select

from app.models import Compra, DetalleCompra, MovimientoInventario, Ubicacion
from app.services import compras as servicio_compras
from app.tiempo import hoy_colombia

URL = "/api/v1/compras"


@pytest.fixture
def mundo(auth_client, admin_headers, sesiones):
    """Ubicaciones, 4 productos y un proveedor listos para comprar."""
    with sesiones() as db:
        db.add_all([Ubicacion(nombre="Bodega"), Ubicacion(nombre="Camión")])
        db.commit()
    productos = {}
    for nombre in ["Pica", "Segunda", "Primera", "Extra"]:
        productos[nombre] = auth_client.post("/api/v1/productos", json={"nombre": nombre}, headers=admin_headers).json()["id"]
    proveedor_id = auth_client.post("/api/v1/proveedores", json={"nombre": "Proveedor A"}, headers=admin_headers).json()["id"]
    return SimpleNamespace(productos=productos, proveedor_id=proveedor_id)


def linea(mundo, nombre="Primera", cantidad=100, precio=18000):
    return {"producto_id": mundo.productos[nombre], "cantidad_bolsas": cantidad, "precio_compra_unitario": precio}


def comprar(client, headers, mundo, lineas=None, **extra):
    cuerpo = {"proveedor_id": mundo.proveedor_id, "lineas": lineas if lineas is not None else [linea(mundo)], **extra}
    return client.post(URL, json=cuerpo, headers=headers)


def contar(sesiones):
    with sesiones() as db:
        return tuple(db.scalar(select(func.count()).select_from(m)) for m in (Compra, DetalleCompra, MovimientoInventario))


def existencias(sesiones):
    """{(producto_id, ubicacion): bolsas}"""
    with sesiones() as db:
        filas = db.execute(
            select(MovimientoInventario.producto_id, Ubicacion.nombre, func.sum(MovimientoInventario.cantidad))
            .join(Ubicacion, Ubicacion.id == MovimientoInventario.ubicacion_id)
            .group_by(MovimientoInventario.producto_id, Ubicacion.nombre)
        ).all()
    return {(f[0], f[1]): int(f[2]) for f in filas}


# ---------- protección e inmutabilidad ----------

@pytest.mark.parametrize("metodo,sufijo", [("get", ""), ("post", ""), ("get", "/1")])
def test_todas_las_rutas_exigen_sesion(auth_client, metodo, sufijo):
    r = getattr(auth_client, metodo)(URL + sufijo)
    assert r.status_code == 401 and r.json()["error"]["code"] == "not_authenticated"


@pytest.mark.parametrize("metodo", ["patch", "put", "delete"])
def test_una_compra_no_se_edita_ni_se_borra(auth_client, admin_headers, mundo, metodo):
    comprar(auth_client, admin_headers, mundo)
    assert getattr(auth_client, metodo)(f"{URL}/1", headers=admin_headers).status_code == 405


# ---------- registrar: lo que debe pasar ----------

def test_registrar_compra_crea_documento_lineas_y_entrada_a_bodega(auth_client, admin_headers, mundo, sesiones):
    r = comprar(
        auth_client, admin_headers, mundo,
        lineas=[linea(mundo, "Primera", 100, 18000), linea(mundo, "Extra", 60, 24000)],
        referencia="FAC-001", observaciones="Llegó en la mañana",
    )
    assert r.status_code == 201
    c = r.json()
    assert c["id"] == 1 and c["referencia"] == "FAC-001" and c["proveedor"] == {"id": mundo.proveedor_id, "nombre": "Proveedor A"}
    assert c["total_bolsas"] == 160
    assert c["total_valor"] == 100 * 18000 + 60 * 24000
    assert [(d["producto"], d["cantidad_bolsas"], d["precio_compra_unitario"], d["subtotal"]) for d in c["detalles"]] == [
        ("Primera", 100, 18000, 1_800_000), ("Extra", 60, 24000, 1_440_000)]
    assert c["creado_en"].endswith("Z")

    assert contar(sesiones) == (1, 2, 2)
    assert existencias(sesiones) == {
        (mundo.productos["Primera"], "Bodega"): 100,
        (mundo.productos["Extra"], "Bodega"): 60,
    }


def test_cada_compra_suma_una_sola_vez(auth_client, admin_headers, mundo, sesiones):
    comprar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 100)])
    comprar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 40, 19000)])
    assert existencias(sesiones)[(mundo.productos["Primera"], "Bodega")] == 140
    assert contar(sesiones) == (2, 2, 2)


def test_el_precio_de_cada_compra_queda_en_su_linea(auth_client, admin_headers, mundo):
    comprar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 10, 18000)])
    comprar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 10, 19500.50)])
    assert auth_client.get(f"{URL}/1", headers=admin_headers).json()["detalles"][0]["precio_compra_unitario"] == 18000
    assert auth_client.get(f"{URL}/2", headers=admin_headers).json()["detalles"][0]["precio_compra_unitario"] == 19500.5


def test_dinero_exacto_con_decimales(auth_client, admin_headers, mundo):
    r = comprar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 3, 19999.99)])
    assert r.json()["total_valor"] == 59999.97


def test_precio_como_texto_tambien_se_acepta(auth_client, admin_headers, mundo):
    assert comprar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 3, "18000.50")]).status_code == 201


def test_sin_fecha_usa_hoy_en_colombia(auth_client, admin_headers, mundo):
    assert comprar(auth_client, admin_headers, mundo).json()["fecha"] == hoy_colombia().isoformat()


def test_compra_de_hoy_registra_el_movimiento_ahora(auth_client, admin_headers, mundo, sesiones):
    comprar(auth_client, admin_headers, mundo)
    with sesiones() as db:
        momento = db.scalar(select(MovimientoInventario.fecha_hora))
    assert abs((datetime.now(timezone.utc).replace(tzinfo=None) - momento).total_seconds()) < 60


def test_compra_de_otro_dia_registra_el_movimiento_a_mediodia_de_colombia(auth_client, admin_headers, mundo, sesiones):
    fecha = hoy_colombia() - timedelta(days=3)
    assert comprar(auth_client, admin_headers, mundo, fecha=fecha.isoformat()).status_code == 201
    with sesiones() as db:
        momento = db.scalar(select(MovimientoInventario.fecha_hora))
    assert momento == datetime.combine(fecha, time(17, 0))  # 12:00 en UTC-5 = 17:00 UTC


def test_limpia_espacios_y_vacios(auth_client, admin_headers, mundo):
    c = comprar(auth_client, admin_headers, mundo, referencia="  FAC-9  ", observaciones="   ").json()
    assert c["referencia"] == "FAC-9" and c["observaciones"] is None


# ---------- atomicidad: todo o nada ----------

def test_si_falla_a_mitad_no_queda_nada_guardado(auth_client, admin_headers, mundo, sesiones, monkeypatch):
    def falla_despues_de_un_movimiento(db, compra, ubicacion_id):
        db.add(MovimientoInventario(
            producto_id=compra.detalles[0].producto_id, ubicacion_id=ubicacion_id, cantidad=1,
            tipo="ENTRADA_COMPRA", detalle_compra_id=compra.detalles[0].id))
        db.flush()  # el movimiento ya está en la transacción...
        raise RuntimeError("falla simulada")  # ...y entonces todo se cae

    monkeypatch.setattr(servicio_compras, "_crear_movimientos", falla_despues_de_un_movimiento)
    r = comprar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera"), linea(mundo, "Extra")])
    assert r.status_code == 500 and r.json()["error"]["code"] == "internal_error"
    assert contar(sesiones) == (0, 0, 0)  # ni compra, ni líneas, ni movimientos
    assert existencias(sesiones) == {}


def test_el_sistema_sigue_funcionando_despues_de_una_falla(auth_client, admin_headers, mundo, sesiones, monkeypatch):
    original = servicio_compras._crear_movimientos
    monkeypatch.setattr(servicio_compras, "_crear_movimientos", lambda *a: (_ for _ in ()).throw(RuntimeError("x")))
    assert comprar(auth_client, admin_headers, mundo).status_code == 500
    monkeypatch.setattr(servicio_compras, "_crear_movimientos", original)
    assert comprar(auth_client, admin_headers, mundo).status_code == 201
    assert contar(sesiones) == (1, 1, 1)


def test_sin_ubicacion_bodega_no_guarda_nada(auth_client, admin_headers, mundo, sesiones):
    with sesiones() as db:
        db.query(Ubicacion).delete()
        db.commit()
    r = comprar(auth_client, admin_headers, mundo)
    assert r.status_code == 500 and r.json()["error"]["code"] == "location_missing"
    assert contar(sesiones) == (0, 0, 0)


# ---------- referencias inválidas ----------

def test_proveedor_inexistente(auth_client, admin_headers, mundo, sesiones):
    r = auth_client.post(URL, json={"proveedor_id": 999, "lineas": [linea(mundo)]}, headers=admin_headers)
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_supplier"
    assert contar(sesiones) == (0, 0, 0)


def test_proveedor_inactivo(auth_client, admin_headers, mundo, sesiones):
    auth_client.patch(f"/api/v1/proveedores/{mundo.proveedor_id}", json={"activo": False}, headers=admin_headers)
    r = comprar(auth_client, admin_headers, mundo)
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_supplier"
    assert contar(sesiones) == (0, 0, 0)


def test_productos_inexistente_o_inactivo_se_reportan_por_linea(auth_client, admin_headers, mundo, sesiones):
    auth_client.patch(f"/api/v1/productos/{mundo.productos['Pica']}", json={"activo": False}, headers=admin_headers)
    r = comprar(auth_client, admin_headers, mundo, lineas=[
        linea(mundo, "Primera"), linea(mundo, "Pica"), {"producto_id": 999, "cantidad_bolsas": 1, "precio_compra_unitario": 1}])
    assert r.status_code == 422
    error = r.json()["error"]
    assert error["code"] == "invalid_products"
    assert [(d["linea"], d["mensaje"]) for d in error["details"]] == [(2, "El producto está inactivo."), (3, "El producto no existe.")]
    assert contar(sesiones) == (0, 0, 0)  # la línea buena tampoco se guarda


# ---------- datos inválidos ----------

@pytest.mark.parametrize("cuerpo_lineas", [
    [],
    [{"producto_id": 1, "cantidad_bolsas": 0, "precio_compra_unitario": 100}],
    [{"producto_id": 1, "cantidad_bolsas": -5, "precio_compra_unitario": 100}],
    [{"producto_id": 1, "cantidad_bolsas": 2.5, "precio_compra_unitario": 100}],
    [{"producto_id": 1, "cantidad_bolsas": 1_000_001, "precio_compra_unitario": 100}],
    [{"producto_id": 1, "cantidad_bolsas": 1, "precio_compra_unitario": 0}],
    [{"producto_id": 1, "cantidad_bolsas": 1, "precio_compra_unitario": -1}],
    [{"producto_id": 1, "cantidad_bolsas": 1, "precio_compra_unitario": 18000.123}],
    [{"producto_id": 1, "cantidad_bolsas": 1, "precio_compra_unitario": "mucho"}],
    [{"producto_id": 0, "cantidad_bolsas": 1, "precio_compra_unitario": 100}],
    [{"producto_id": 1, "cantidad_bolsas": 1}],
    [{"producto_id": 1, "cantidad_bolsas": 1, "precio_compra_unitario": 100, "descuento": 5}],
    [{"producto_id": 1, "cantidad_bolsas": 1, "precio_compra_unitario": 100}] * 51,
])
def test_lineas_invalidas(auth_client, admin_headers, mundo, sesiones, cuerpo_lineas):
    r = auth_client.post(URL, json={"proveedor_id": mundo.proveedor_id, "lineas": cuerpo_lineas}, headers=admin_headers)
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"
    assert contar(sesiones) == (0, 0, 0)


def test_producto_repetido_en_la_misma_compra(auth_client, admin_headers, mundo):
    r = comprar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Primera", 10), linea(mundo, "Primera", 5)])
    assert r.status_code == 422
    assert "repetidos" in r.json()["error"]["details"][0]["mensaje"]


@pytest.mark.parametrize("extra", [
    {"fecha": (hoy_colombia() + timedelta(days=1)).isoformat()},
    {"fecha": "31-12-2026"},
    {"fecha": "ayer"},
    {"referencia": "r" * 61},
    {"observaciones": "o" * 501},
    {"campo_inventado": 1},
    {"proveedor_id": 0},
    {"proveedor_id": "uno"},
])
def test_cabecera_invalida(auth_client, admin_headers, mundo, extra):
    cuerpo = {"proveedor_id": mundo.proveedor_id, "lineas": [linea(mundo)], **extra}
    r = auth_client.post(URL, json=cuerpo, headers=admin_headers)
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


def test_cuerpo_vacio(auth_client, admin_headers):
    assert auth_client.post(URL, json={}, headers=admin_headers).status_code == 422


# ---------- consultar ----------

def test_obtener_compra(auth_client, admin_headers, mundo):
    comprar(auth_client, admin_headers, mundo, lineas=[linea(mundo, "Extra", 5, 24000)])
    r = auth_client.get(f"{URL}/1", headers=admin_headers)
    assert r.status_code == 200 and r.json()["detalles"][0]["producto"] == "Extra"


def test_obtener_inexistente_da_404(auth_client, admin_headers):
    r = auth_client.get(f"{URL}/999", headers=admin_headers)
    assert r.status_code == 404 and r.json()["error"]["code"] == "purchase_not_found"


def test_id_no_numerico(auth_client, admin_headers):
    assert auth_client.get(f"{URL}/abc", headers=admin_headers).status_code == 422


def _tres_compras(client, headers, mundo):
    otro = client.post("/api/v1/proveedores", json={"nombre": "Proveedor B"}, headers=headers).json()["id"]
    hoy = hoy_colombia()
    comprar(client, headers, mundo, fecha=(hoy - timedelta(days=10)).isoformat(),
            lineas=[linea(mundo, "Primera", 100, 18000), linea(mundo, "Extra", 60, 24000)])          # id 1
    client.post(URL, json={"proveedor_id": otro, "fecha": (hoy - timedelta(days=2)).isoformat(),
                           "lineas": [linea(mundo, "Segunda", 80, 14000)]}, headers=headers)          # id 2
    comprar(client, headers, mundo, fecha=hoy.isoformat(), lineas=[linea(mundo, "Pica", 10, 10000)])  # id 3
    return otro, hoy


def test_listar_ordenado_por_fecha_con_totales(auth_client, admin_headers, mundo):
    _tres_compras(auth_client, admin_headers, mundo)
    r = auth_client.get(URL, headers=admin_headers).json()
    assert [c["id"] for c in r["items"]] == [3, 2, 1]
    assert (r["total"], r["limit"], r["offset"]) == (3, 50, 0)
    primera = r["items"][2]
    assert primera["lineas"] == 2 and primera["total_bolsas"] == 160 and primera["total_valor"] == 3_240_000
    assert primera["proveedor"] == "Proveedor A"


def test_listar_filtra_por_proveedor(auth_client, admin_headers, mundo):
    otro, _ = _tres_compras(auth_client, admin_headers, mundo)
    r = auth_client.get(URL, params={"proveedor_id": otro}, headers=admin_headers).json()
    assert [c["id"] for c in r["items"]] == [2] and r["total"] == 1


def test_listar_filtra_por_fechas(auth_client, admin_headers, mundo):
    _, hoy = _tres_compras(auth_client, admin_headers, mundo)
    desde = (hoy - timedelta(days=5)).isoformat()
    assert [c["id"] for c in auth_client.get(URL, params={"desde": desde}, headers=admin_headers).json()["items"]] == [3, 2]
    hasta = (hoy - timedelta(days=5)).isoformat()
    assert [c["id"] for c in auth_client.get(URL, params={"hasta": hasta}, headers=admin_headers).json()["items"]] == [1]
    # inclusive en ambos extremos
    dia = (hoy - timedelta(days=2)).isoformat()
    assert [c["id"] for c in auth_client.get(URL, params={"desde": dia, "hasta": dia}, headers=admin_headers).json()["items"]] == [2]


def test_listar_pagina(auth_client, admin_headers, mundo):
    _tres_compras(auth_client, admin_headers, mundo)
    r = auth_client.get(URL, params={"limit": 1, "offset": 1}, headers=admin_headers).json()
    assert [c["id"] for c in r["items"]] == [2] and r["total"] == 3


@pytest.mark.parametrize("params", [
    {"desde": "2026-12-31", "hasta": "2026-01-01"}, {"desde": "hoy"}, {"limit": 0}, {"limit": 201}, {"offset": -1}, {"proveedor_id": 0},
])
def test_listar_con_parametros_invalidos(auth_client, admin_headers, params):
    assert auth_client.get(URL, params=params, headers=admin_headers).status_code == 422
