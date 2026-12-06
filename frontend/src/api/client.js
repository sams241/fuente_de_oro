/**
 * Cliente HTTP único de la aplicación. Todo el acceso a la API pasa por aquí, así:
 *  - la URL base y la cabecera Authorization se ponen en un solo lugar;
 *  - todos los errores salen como `ApiError`, con el mismo formato que usa el backend
 *    ({ error: { code, message, details } }) más dos códigos propios: "network_error" y "timeout";
 *  - si el backend responde 401 por sesión inválida o vencida, se avisa a la capa de sesión para cerrar sesión.
 */
import { API_URL } from "../config.js";

export class ApiError extends Error {
  constructor({ status = 0, code = "unknown_error", message = "Ocurrió un error inesperado.", details = null }) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

const CODIGOS_SESION_INVALIDA = new Set(["not_authenticated", "token_expired", "invalid_token"]);

let proveedorDeToken = () => null;
let alSesionInvalida = () => {};

/** La capa de sesión registra cómo obtener el token actual. */
export function setProveedorDeToken(fn) {
  proveedorDeToken = fn ?? (() => null);
}

/** La capa de sesión registra qué hacer si el backend dice que la sesión ya no sirve. */
export function setAlSesionInvalida(fn) {
  alSesionInvalida = fn ?? (() => {});
}

function armarUrl(ruta, params) {
  const url = new URL(API_URL + ruta);
  for (const [clave, valor] of Object.entries(params ?? {})) {
    if (valor !== undefined && valor !== null && valor !== "") url.searchParams.set(clave, String(valor));
  }
  return url.toString();
}

async function leerJson(respuesta) {
  const texto = await respuesta.text();
  if (!texto) return null;
  try {
    return JSON.parse(texto);
  } catch {
    return null;
  }
}

/**
 * @param {string} ruta  p. ej. "/api/v1/pedidos"
 * @param {object} [opciones]
 * @param {"GET"|"POST"|"PATCH"|"PUT"|"DELETE"} [opciones.metodo]
 * @param {object} [opciones.params]   parámetros de la URL (se omiten los vacíos)
 * @param {object} [opciones.cuerpo]   cuerpo JSON
 * @param {URLSearchParams} [opciones.formulario]  cuerpo application/x-www-form-urlencoded (solo el login)
 * @param {object} [opciones.cabeceras]  cabeceras extra (p. ej. Idempotency-Key)
 * @param {boolean} [opciones.autenticada=true]  si false, no envía el token
 * @param {number} [opciones.timeoutMs=20000]
 * @param {AbortSignal} [opciones.signal]  para cancelar desde fuera (p. ej. al salir de la pantalla)
 * @param {boolean} [opciones.conMeta=false]  si true devuelve { datos, status, cabeceras } en vez de solo los datos
 */
export async function request(ruta, opciones = {}) {
  const {
    metodo = "GET", params, cuerpo, formulario, cabeceras = {}, autenticada = true,
    timeoutMs = 20000, signal, conMeta = false,
  } = opciones;

  const headers = { Accept: "application/json", ...cabeceras };
  let body;
  if (formulario) {
    headers["Content-Type"] = "application/x-www-form-urlencoded";
    body = formulario.toString();
  } else if (cuerpo !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(cuerpo);
  }
  const token = autenticada ? proveedorDeToken() : null;
  if (token) headers.Authorization = `Bearer ${token}`;

  const controlador = new AbortController();
  let vencio = false;
  const temporizador = setTimeout(() => {
    vencio = true;
    controlador.abort();
  }, timeoutMs);
  const cancelarPorFuera = () => controlador.abort();
  if (signal) {
    if (signal.aborted) controlador.abort();
    else signal.addEventListener("abort", cancelarPorFuera, { once: true });
  }

  let respuesta;
  try {
    respuesta = await fetch(armarUrl(ruta, params), { method: metodo, headers, body, signal: controlador.signal });
  } catch (error) {
    if (vencio) {
      throw new ApiError({ code: "timeout", message: "El servidor tardó demasiado en responder. Inténtalo de nuevo." });
    }
    if (error?.name === "AbortError") throw error; // cancelado a propósito: quien llamó lo ignora
    throw new ApiError({
      code: "network_error",
      message: "No se pudo conectar con el servidor. Revisa tu conexión e inténtalo de nuevo.",
    });
  } finally {
    clearTimeout(temporizador);
    signal?.removeEventListener("abort", cancelarPorFuera);
  }

  const datos = await leerJson(respuesta);

  if (!respuesta.ok) {
    const e = datos?.error ?? {};
    const error = new ApiError({
      status: respuesta.status,
      code: e.code ?? `http_${respuesta.status}`,
      message: e.message ?? "El servidor respondió con un error.",
      details: e.details ?? null,
    });
    if (autenticada && respuesta.status === 401 && CODIGOS_SESION_INVALIDA.has(error.code)) alSesionInvalida(error);
    throw error;
  }
  return conMeta ? { datos, status: respuesta.status, cabeceras: respuesta.headers } : datos;
}
