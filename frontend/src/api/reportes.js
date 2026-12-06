import { request } from "./client.js";

export const ventas = (params, opciones) => request("/api/v1/reportes/ventas", { params, ...opciones });
