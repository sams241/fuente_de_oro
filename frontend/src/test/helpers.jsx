import { render } from "@testing-library/react";
import { StrictMode } from "react";
import { vi } from "vitest";
import { MemoryRouter } from "react-router-dom";
import App from "../App.jsx";
import { AuthProvider } from "../auth/AuthContext.jsx";
import { guardarSesion } from "../auth/storage.js";

export function respuesta(cuerpo, { status = 200, headers = {} } = {}) {
  return new Response(cuerpo === undefined ? null : JSON.stringify(cuerpo), {
    status, headers: { "Content-Type": "application/json", ...headers },
  });
}

/** Manejador que responde con el error en el formato del backend. */
export const fallar = (status, code, message, details) => () => respuesta({ error: { code, message, ...(details ? { details } : {}) } }, { status });
/** Manejador que simula que no hay red. */
export const sinRed = () => () => { throw new TypeError("Failed to fetch"); };

/**
 * Simula fetch. `rutas`: { "GET /api/v1/auth/me": cuerpo | (ctx) => Response | cuerpo }.
 * Devuelve el mock, con `.llamadas` (clave, url, init) para comprobar qué se pidió.
 */
export function mockApi(rutas) {
  const llamadas = [];
  const fn = vi.fn(async (url, init = {}) => {
    const u = new URL(url);
    const clave = `${init.method ?? "GET"} ${u.pathname}`;
    llamadas.push({ clave, url: u, init });
    const manejador = rutas[clave];
    if (manejador === undefined) throw new Error(`Sin respuesta simulada para ${clave}`);
    const r = typeof manejador === "function" ? await manejador({ url: u, init }) : manejador;
    return r instanceof Response ? r : respuesta(r);
  });
  fn.llamadas = llamadas;
  globalThis.fetch = fn;
  return fn;
}

export function conSesion(extra = {}) {
  guardarSesion({ token: "token-de-prueba", expiraEn: Date.now() + 3600_000, usuario: "admin", ...extra });
}

export function renderizarApp(ruta = "/", { estricto = false } = {}) {
  const arbol = (
    <MemoryRouter initialEntries={[ruta]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>
  );
  return render(estricto ? <StrictMode>{arbol}</StrictMode> : arbol);
}

// ---------- datos de ejemplo con la forma EXACTA de las respuestas del backend ----------
export const existenciasEjemplo = (cambios = {}) => ({
  items: [
    { producto_id: 1, producto: "Extra", activo: true, total: 40, por_ubicacion: [
      { ubicacion_id: 1, ubicacion: "Bodega", bolsas: 25 }, { ubicacion_id: 2, ubicacion: "Camión", bolsas: 15 }] },
    { producto_id: 3, producto: "Primera", activo: true, total: 70, por_ubicacion: [
      { ubicacion_id: 1, ubicacion: "Bodega", bolsas: 40 }, { ubicacion_id: 2, ubicacion: "Camión", bolsas: 30 }] },
  ],
  totales_por_ubicacion: [
    { ubicacion_id: 1, ubicacion: "Bodega", bolsas: 65 }, { ubicacion_id: 2, ubicacion: "Camión", bolsas: 45 }],
  total_general: 110,
  ...cambios,
});

export const pedidosEjemplo = (items = [], total = items.length) => ({ items, total, limit: 5, offset: 0 });
export const pedidoResumen = (cambios = {}) => ({
  id: 1, fecha: "2026-12-03", estado: "ABIERTO", tienda_id: 1, tienda: "Tienda La Esquina", lineas: 2,
  bolsas_solicitadas: 25, bolsas_entregadas: 10, bolsas_pendientes: 15, valor_acordado: 525000, ...cambios,
});
export const ventasEjemplo = (cambios = {}) => ({
  desde: "2026-12-01", hasta: "2026-12-04", agrupar_por: "dia", entregas: 2, total_bolsas: 19, total_valor: 413000,
  filas: [], ...cambios,
});

/** Rutas del backend con respuestas normales; las pruebas sobrescriben lo que necesiten. */
export const rutasNormales = (cambios = {}) => ({
  "GET /api/v1/auth/me": { id: 1, nombre_usuario: "admin" },
  "GET /api/v1/inventario/existencias": existenciasEjemplo(),
  "GET /api/v1/inventario/saldos-negativos": [],
  "GET /api/v1/pedidos": pedidosEjemplo(),
  "GET /api/v1/reportes/ventas": ventasEjemplo(),
  ...cambios,
});

// ---------- catálogos ----------
export const paginaDe = (items, total = items.length) => ({ items, total, limit: 20, offset: 0 });
export const producto = (c = {}) => ({ id: 1, nombre: "Primera", descripcion: "Plátano de primera", activo: true, ...c });
export const proveedor = (c = {}) => ({ id: 1, nombre: "Cosechas del Llano", telefono: "320 123 4567", direccion: "Vereda La Esperanza", activo: true, ...c });
export const tienda = (c = {}) => ({ id: 1, nombre: "Tienda La Esquina", contacto: "Doña Marta", telefono: "601 555 1234", direccion: "Calle 1 # 2-3", activo: true, ...c });
