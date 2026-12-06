import { request } from "./client.js";

/** El backend recibe el login como formulario (OAuth2): usuario y contraseña. */
export function login(usuario, clave) {
  const formulario = new URLSearchParams({ username: usuario, password: clave });
  return request("/api/v1/auth/login", { metodo: "POST", formulario, autenticada: false });
}

export function obtenerSesion(opciones) {
  return request("/api/v1/auth/me", opciones);
}
