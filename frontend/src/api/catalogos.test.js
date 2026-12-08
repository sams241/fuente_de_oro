import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { setProveedorDeToken } from "./client.js";
import { productosApi, proveedoresApi, tiendasApi } from "./catalogos.js";
import { mockApi } from "../test/helpers.jsx";

beforeEach(() => setProveedorDeToken(() => "t"));
afterEach(() => setProveedorDeToken(null));

describe.each([["productos", productosApi], ["proveedores", proveedoresApi], ["tiendas", tiendasApi]])("API de %s", (ruta, api) => {
  const base = `/api/v1/${ruta}`;

  it("listar envía los filtros (omitiendo los vacíos)", async () => {
    const sim = mockApi({ [`GET ${base}`]: { items: [], total: 0 } });
    await api.listar({ activo: true, q: "", limit: 20, offset: 0 });
    expect(Object.fromEntries(sim.llamadas[0].url.searchParams)).toEqual({ activo: "true", limit: "20", offset: "0" });
  });

  it("activo=false sí se envía (no se confunde con 'sin filtro')", async () => {
    const sim = mockApi({ [`GET ${base}`]: { items: [], total: 0 } });
    await api.listar({ activo: false });
    expect(sim.llamadas[0].url.searchParams.get("activo")).toBe("false");
  });

  it("obtener, crear y actualizar usan el método y la ruta correctos", async () => {
    const sim = mockApi({ [`GET ${base}/5`]: { id: 5 }, [`POST ${base}`]: { id: 6 }, [`PATCH ${base}/5`]: { id: 5 } });
    await api.obtener(5);
    await api.crear({ nombre: "X" });
    await api.actualizar(5, { activo: false });
    expect(sim.llamadas.map((l) => l.clave)).toEqual([`GET ${base}/5`, `POST ${base}`, `PATCH ${base}/5`]);
    expect(sim.llamadas[1].init.body).toBe('{"nombre":"X"}');
    expect(sim.llamadas[2].init.body).toBe('{"activo":false}');
    expect(sim.llamadas[0].init.headers.Authorization).toBe("Bearer t");
  });
});
