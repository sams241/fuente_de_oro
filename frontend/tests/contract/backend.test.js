/**
 * Pruebas de CONTRATO: usan el mismo código de la app (src/api/*) contra el backend REAL, y comprueban que las
 * respuestas tengan los campos y tipos que las pantallas leen. Si el backend cambia algo y rompe la interfaz,
 * fallan aquí antes que en el celular.
 * Se ejecutan con:  CONTRACT_PASSWORD=... npm run contract   (ver README, "Pruebas de contrato")
 */
import { beforeAll, describe, expect, it } from "vitest";
import { login, obtenerSesion } from "../../src/api/auth.js";
import { ApiError, setProveedorDeToken } from "../../src/api/client.js";
import { existencias, movimientos, saldosNegativos } from "../../src/api/inventario.js";
import { productosApi, proveedoresApi, tiendasApi } from "../../src/api/catalogos.js";
import { listarPedidos } from "../../src/api/pedidos.js";
import { ventas } from "../../src/api/reportes.js";

const API = process.env.VITE_API_URL ?? "http://127.0.0.1:8000";
const USUARIO = process.env.CONTRACT_USER ?? "admin";
const CLAVE = process.env.CONTRACT_PASSWORD;

/** Comprueba que `valor` tenga cada campo del molde con el tipo indicado ("string", "number", "boolean", "string|null", molde anidado). */
function tieneForma(valor, molde, ruta = "respuesta") {
  for (const [campo, tipo] of Object.entries(molde)) {
    const donde = `${ruta}.${campo}`;
    expect(valor, `${donde} falta`).toHaveProperty(campo);
    const v = valor[campo];
    if (typeof tipo === "string") {
      const permitidos = tipo.split("|");
      const real = v === null ? "null" : Array.isArray(v) ? "array" : typeof v;
      expect(permitidos, `${donde}: se esperaba ${tipo} y llegó ${real}`).toContain(real);
    } else {
      tieneForma(v, tipo, donde);
    }
  }
}

describe.skipIf(!CLAVE)(`contrato con el backend real (${API})`, () => {
  beforeAll(async () => {
    const { access_token } = await login(USUARIO, CLAVE);
    setProveedorDeToken(() => access_token);
  });

  it("login: devuelve el token y su vigencia en segundos", async () => {
    const r = await login(USUARIO, CLAVE);
    tieneForma(r, { access_token: "string", token_type: "string", expires_in: "number" });
    expect(r.expires_in).toBeGreaterThan(0);
  });

  it("login: con una clave incorrecta responde ApiError invalid_credentials (y no cierra sesión)", async () => {
    const error = await login(USUARIO, "esta-no-es-la-clave").catch((e) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 401, code: "invalid_credentials" });
    expect(error.message).toMatch(/incorrectos/);
  });

  it("sesión: /auth/me devuelve el nombre de usuario", async () => {
    tieneForma(await obtenerSesion(), { id: "number", nombre_usuario: "string" });
  });

  it("sin token, el backend responde not_authenticated con el formato de error esperado", async () => {
    setProveedorDeToken(null);
    const error = await existencias().catch((e) => e);
    expect(error).toMatchObject({ status: 401, code: "not_authenticated" });
    const { access_token } = await login(USUARIO, CLAVE);
    setProveedorDeToken(() => access_token);
  });

  it("existencias: la forma que usan Inicio y Existencias", async () => {
    const r = await existencias();
    tieneForma(r, { items: "array", totales_por_ubicacion: "array", total_general: "number" });
    expect(r.items.length).toBeGreaterThan(0);
    tieneForma(r.items[0], { producto_id: "number", producto: "string", activo: "boolean", total: "number", por_ubicacion: "array" });
    tieneForma(r.items[0].por_ubicacion[0], { ubicacion_id: "number", ubicacion: "string", bolsas: "number" });
    tieneForma(r.totales_por_ubicacion[0], { ubicacion_id: "number", ubicacion: "string", bolsas: "number" });
    // la suma de los totales por ubicación coincide con el total general
    expect(r.totales_por_ubicacion.reduce((s, u) => s + u.bolsas, 0)).toBe(r.total_general);
  });

  it("saldos negativos: lista (posiblemente vacía) con la forma esperada", async () => {
    const r = await saldosNegativos();
    expect(Array.isArray(r)).toBe(true);
    for (const f of r) tieneForma(f, { producto: "string", ubicacion: "string", bolsas: "number" });
  });

  it("pedidos abiertos: la forma que usa la tarjeta de Inicio y los parámetros viajan bien", async () => {
    const r = await listarPedidos({ estado: "ABIERTO", limit: 5 });
    tieneForma(r, { items: "array", total: "number", limit: "number", offset: "number" });
    expect(r.limit).toBe(5);
    for (const p of r.items) {
      tieneForma(p, {
        id: "number", fecha: "string", estado: "string", tienda: "string", bolsas_solicitadas: "number",
        bolsas_entregadas: "number", bolsas_pendientes: "number", valor_acordado: "number",
      });
      expect(p.fecha).toMatch(/^\d{4}-\d{2}-\d{2}$/); // día de negocio sin hora: lo que format.js espera
      expect(p.estado).toBe("ABIERTO");
    }
  });

  it("ventas del mes (sin parámetros): la forma que usa la tarjeta de Inicio", async () => {
    const r = await ventas({});
    tieneForma(r, { desde: "string", hasta: "string", agrupar_por: "string", entregas: "number", total_bolsas: "number", total_valor: "number", filas: "array" });
    expect(r.desde.slice(0, 7)).toBe(r.hasta.slice(0, 7)); // por defecto: lo que va del mes
  });

  it("movimientos: instantes en UTC con Z y documento de origen (para las próximas pantallas)", async () => {
    const r = await movimientos({ limit: 3 });
    tieneForma(r, { items: "array", total: "number" });
    for (const m of r.items) {
      tieneForma(m, { id: "number", fecha_hora: "string", fecha: "string", tipo: "string", cantidad: "number", documento: { tipo: "string", id: "number" } });
      expect(m.fecha_hora.endsWith("Z")).toBe(true);
    }
  });


  // ---------- catálogos (5.2): solo lectura y errores que NO escriben nada en tu base de datos ----------
  describe.each([
    ["productos", productosApi, "product_not_found", { nombre: "string", descripcion: "string|null", activo: "boolean" }],
    ["proveedores", proveedoresApi, "supplier_not_found", { nombre: "string", telefono: "string|null", direccion: "string|null", activo: "boolean" }],
    ["tiendas", tiendasApi, "store_not_found", { nombre: "string", contacto: "string|null", telefono: "string|null", direccion: "string|null", activo: "boolean" }],
  ])("catálogo de %s", (ruta, api, codigoNoExiste, molde) => {
    it("listar: forma de la página y filtro por activos", async () => {
      const r = await api.listar({ activo: true, limit: 20, offset: 0 });
      tieneForma(r, { items: "array", total: "number", limit: "number", offset: "number" });
      expect(r.limit).toBe(20);
      for (const item of r.items) {
        tieneForma(item, { id: "number", ...molde });
        expect(item.activo).toBe(true);
      }
    });

    it("la búsqueda por texto ignora mayúsculas (lo que espera la caja de búsqueda)", async () => {
      const { items } = await api.listar({ limit: 1 });
      if (!items.length) return;
      const nombre = items[0].nombre;
      const r = await api.listar({ q: nombre.toUpperCase().slice(0, 4), limit: 200 });
      expect(r.items.map((i) => i.id)).toContain(items[0].id);
    });

    it("obtener: forma del registro; y un id inexistente da 404 con su código", async () => {
      const { items } = await api.listar({ limit: 1 });
      if (items.length) tieneForma(await api.obtener(items[0].id), { id: "number", ...molde });
      const error = await api.obtener(999999999).catch((e) => e);
      expect(error).toMatchObject({ status: 404, code: codigoNoExiste });
    });

    it("actualizar un id inexistente da 404 (sin escribir nada)", async () => {
      const error = await api.actualizar(999999999, { activo: false }).catch((e) => e);
      expect(error).toMatchObject({ status: 404, code: codigoNoExiste });
    });
  });

  it("errores de validación: formato de `details` del que depende la traducción de mensajes (body.<campo>, tipo, mensaje)", async () => {
    const error = await tiendasApi.crear({ nombre: "Tienda de prueba de contrato", telefono: "abc" }).catch((e) => e);
    expect(error).toMatchObject({ status: 422, code: "validation_error" });
    const detalle = error.details.find((d) => d.campo === "body.telefono");
    expect(detalle, "falta el detalle del teléfono").toBeTruthy();
    tieneForma(detalle, { campo: "string", mensaje: "string", tipo: "string" });
    expect(detalle.mensaje).toMatch(/^Value error, /); // la interfaz quita este prefijo
  });

  it("errores de validación: nombre vacío o demasiado largo se reportan en body.nombre", async () => {
    const vacio = await productosApi.crear({ nombre: "" }).catch((e) => e);
    expect(vacio.details.map((d) => d.campo)).toContain("body.nombre");
    const largo = await productosApi.crear({ nombre: "x".repeat(51) }).catch((e) => e);
    expect(largo.details.find((d) => d.campo === "body.nombre").tipo).toBe("string_too_long");
  });

  it("producto repetido: 409 duplicate_name (sin escribir nada)", async () => {
    const { items } = await productosApi.listar({ limit: 1 });
    if (!items.length) return;
    const error = await productosApi.crear({ nombre: items[0].nombre.toLowerCase() }).catch((e) => e);
    expect(error).toMatchObject({ status: 409, code: "duplicate_name" });
    expect(error.message).toMatch(/Ya existe/);
  });

  it("CORS: el backend permite el origen del servidor de desarrollo", async () => {
    const r = await fetch(`${API}/api/v1/entregas`, {
      method: "OPTIONS",
      headers: { Origin: "http://localhost:5173", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "authorization,content-type,idempotency-key" },
    });
    expect(r.status).toBe(200);
    expect(r.headers.get("access-control-allow-origin")).toBe("http://localhost:5173");
    expect(r.headers.get("access-control-allow-headers").toLowerCase()).toContain("idempotency-key");
  });
});
