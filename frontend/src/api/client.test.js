import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { login } from "./auth.js";
import { ApiError, request, setAlSesionInvalida, setProveedorDeToken } from "./client.js";
import { fallar, mockApi, respuesta, sinRed } from "../test/helpers.jsx";

beforeEach(() => {
  setProveedorDeToken(() => "mi-token");
  setAlSesionInvalida(() => {});
});
afterEach(() => {
  setProveedorDeToken(null);
  setAlSesionInvalida(null);
});

describe("request", () => {
  it("arma la URL con los parámetros, omitiendo los vacíos, y envía el token", async () => {
    const fetchSim = mockApi({ "GET /api/v1/cosas": { ok: true } });
    const datos = await request("/api/v1/cosas", { params: { a: 1, b: "", c: null, d: undefined, e: "x y", f: 0 } });
    expect(datos).toEqual({ ok: true });
    const { url, init } = fetchSim.llamadas[0];
    expect([...url.searchParams.entries()]).toEqual([["a", "1"], ["e", "x y"], ["f", "0"]]);
    expect(init.headers.Authorization).toBe("Bearer mi-token");
  });

  it("no envía el token si la llamada no es autenticada", async () => {
    const fetchSim = mockApi({ "GET /x": {} });
    await request("/x", { autenticada: false });
    expect(fetchSim.llamadas[0].init.headers.Authorization).toBeUndefined();
  });

  it("envía el cuerpo JSON y las cabeceras extra (p. ej. Idempotency-Key)", async () => {
    const fetchSim = mockApi({ "POST /api/v1/entregas": { id: 1 } });
    await request("/api/v1/entregas", { metodo: "POST", cuerpo: { pedido_id: 1 }, cabeceras: { "Idempotency-Key": "abc-12345" } });
    const { init } = fetchSim.llamadas[0];
    expect(init.body).toBe('{"pedido_id":1}');
    expect(init.headers["Content-Type"]).toBe("application/json");
    expect(init.headers["Idempotency-Key"]).toBe("abc-12345");
  });

  it("convierte los errores del backend en ApiError con su código, mensaje y detalles", async () => {
    mockApi({ "POST /x": fallar(409, "insufficient_stock", "Saldo negativo.", [{ linea: 1, disponible: 5 }]) });
    const error = await request("/x", { metodo: "POST", cuerpo: {} }).catch((e) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 409, code: "insufficient_stock", message: "Saldo negativo.", details: [{ linea: 1, disponible: 5 }] });
  });

  it("maneja una respuesta de error que no es JSON", async () => {
    mockApi({ "GET /x": () => new Response("<html>Bad gateway</html>", { status: 502 }) });
    const error = await request("/x").catch((e) => e);
    expect(error).toMatchObject({ status: 502, code: "http_502" });
    expect(error.message).toMatch(/error/i);
  });

  it("si no hay red, lanza network_error con un mensaje claro en español", async () => {
    mockApi({ "GET /x": sinRed() });
    const error = await request("/x").catch((e) => e);
    expect(error).toMatchObject({ code: "network_error" });
    expect(error.message).toMatch(/conexión/i);
  });

  it("si el servidor tarda más del tiempo permitido, lanza timeout", async () => {
    globalThis.fetch = vi.fn((_url, init) => new Promise((_ok, no) => init.signal.addEventListener("abort", () => no(new DOMException("abortado", "AbortError")))));
    const error = await request("/x", { timeoutMs: 20 }).catch((e) => e);
    expect(error).toMatchObject({ code: "timeout" });
  });

  it("si quien llama cancela, se relanza AbortError (no es un error para mostrar)", async () => {
    globalThis.fetch = vi.fn((_url, init) => new Promise((_ok, no) => init.signal.addEventListener("abort", () => no(new DOMException("abortado", "AbortError")))));
    const controlador = new AbortController();
    const promesa = request("/x", { signal: controlador.signal }).catch((e) => e);
    controlador.abort();
    expect((await promesa).name).toBe("AbortError");
  });

  it("con conMeta devuelve también el status y las cabeceras (para distinguir 201 de 200 repetida)", async () => {
    mockApi({ "POST /x": () => respuesta({ id: 7 }, { status: 200, headers: { "Idempotent-Replayed": "true" } }) });
    const r = await request("/x", { metodo: "POST", cuerpo: {}, conMeta: true });
    expect(r.status).toBe(200);
    expect(r.datos).toEqual({ id: 7 });
    expect(r.cabeceras.get("Idempotent-Replayed")).toBe("true");
  });
});

describe("sesión inválida (401)", () => {
  it.each(["not_authenticated", "token_expired", "invalid_token"])("avisa a la capa de sesión con %s", async (code) => {
    const alerta = vi.fn();
    setAlSesionInvalida(alerta);
    mockApi({ "GET /x": fallar(401, code, "Sesión vencida.") });
    await request("/x").catch(() => {});
    expect(alerta).toHaveBeenCalledTimes(1);
    expect(alerta.mock.calls[0][0]).toMatchObject({ code });
  });

  it("NO cierra la sesión por credenciales incorrectas en el login", async () => {
    const alerta = vi.fn();
    setAlSesionInvalida(alerta);
    mockApi({ "POST /api/v1/auth/login": fallar(401, "invalid_credentials", "Usuario o contraseña incorrectos.") });
    const error = await login("admin", "mala").catch((e) => e);
    expect(error.code).toBe("invalid_credentials");
    expect(alerta).not.toHaveBeenCalled();
  });

  it("el login envía un formulario y sin token", async () => {
    const fetchSim = mockApi({ "POST /api/v1/auth/login": { access_token: "t", token_type: "bearer", expires_in: 3600 } });
    await login("admin", "clave con & símbolos=");
    const { init } = fetchSim.llamadas[0];
    expect(init.headers["Content-Type"]).toBe("application/x-www-form-urlencoded");
    expect(init.headers.Authorization).toBeUndefined();
    expect(new URLSearchParams(init.body).get("password")).toBe("clave con & símbolos=");
  });
});
