import { request } from "./client.js";

/**
 * Los tres catálogos (productos, proveedores, tiendas) tienen las mismas cuatro operaciones en el backend:
 * listar, consultar, crear y actualizar (desactivar = actualizar `activo`). No existe DELETE a propósito.
 */
function crearApiCatalogo(base) {
  return {
    listar: (params, opciones) => request(base, { params, ...opciones }),
    obtener: (id, opciones) => request(`${base}/${id}`, opciones),
    crear: (cuerpo, opciones) => request(base, { metodo: "POST", cuerpo, ...opciones }),
    actualizar: (id, cambios, opciones) => request(`${base}/${id}`, { metodo: "PATCH", cuerpo: cambios, ...opciones }),
  };
}

export const productosApi = crearApiCatalogo("/api/v1/productos");
export const proveedoresApi = crearApiCatalogo("/api/v1/proveedores");
export const tiendasApi = crearApiCatalogo("/api/v1/tiendas");
