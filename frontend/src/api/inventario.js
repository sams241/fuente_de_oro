import { request } from "./client.js";

export const existencias = (opciones) => request("/api/v1/inventario/existencias", opciones);
export const saldosNegativos = (opciones) => request("/api/v1/inventario/saldos-negativos", opciones);
export const movimientos = (params, opciones) => request("/api/v1/inventario/movimientos", { params, ...opciones });
