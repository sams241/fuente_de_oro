import { request } from "./client.js";

export const listarPedidos = (params, opciones) => request("/api/v1/pedidos", { params, ...opciones });
