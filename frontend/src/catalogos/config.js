/**
 * Configuración de los catálogos. Cada uno declara sus campos y sus textos; las pantallas (Lista y Formulario) son
 * las mismas para los tres. Para agregar otro catálogo basta con sumar un objeto aquí y su API en src/api/catalogos.js.
 *
 * Los límites (`max`) deben coincidir con los del backend (app/schemas/*.py).
 */
import { productosApi, proveedoresApi, tiendasApi } from "../api/catalogos.js";

const unir = (...partes) => partes.filter(Boolean).join(" · ");

export const CATALOGOS = [
  {
    ruta: "productos",
    titulo: "Productos",
    descripcion: "Los tipos de plátano que vendes (Pica, Segunda, Primera, Extra).",
    api: productosApi,
    buscarPlaceholder: "Buscar un producto",
    campos: [
      { nombre: "nombre", etiqueta: "Nombre", max: 50, requerido: true, autoComplete: "off", autoCapitalize: "words" },
      { nombre: "descripcion", etiqueta: "Descripción", max: 255, multilinea: true, ayuda: "Opcional." },
    ],
    resumen: (item) => item.descripcion ?? "",
    textos: {
      nuevo: "Nuevo producto", editar: "Editar producto",
      vacio: "Todavía no hay productos", vacioAyuda: "Crea el primero con el botón «Nuevo».",
      creado: "Producto creado.", guardado: "Cambios guardados.", desactivado: "Producto desactivado.", reactivado: "Producto reactivado.",
      noExiste: "Este producto no existe.",
      desactivarAviso: "Dejará de aparecer para comprar y pedir. Su historial y sus existencias se conservan, y puedes reactivarlo cuando quieras.",
    },
  },
  {
    ruta: "proveedores",
    titulo: "Proveedores",
    descripcion: "A quién le compras el plátano.",
    api: proveedoresApi,
    buscarPlaceholder: "Buscar un proveedor",
    campos: [
      { nombre: "nombre", etiqueta: "Nombre", max: 120, requerido: true, autoComplete: "off", autoCapitalize: "words" },
      { nombre: "telefono", etiqueta: "Teléfono", max: 30, tipo: "telefono", inputMode: "tel", autoComplete: "off", ayuda: "Opcional. Ejemplo: 320 123 4567" },
      { nombre: "direccion", etiqueta: "Dirección", max: 255, multilinea: true, ayuda: "Opcional." },
    ],
    resumen: (item) => unir(item.telefono, item.direccion),
    textos: {
      nuevo: "Nuevo proveedor", editar: "Editar proveedor",
      vacio: "Todavía no hay proveedores", vacioAyuda: "Crea el primero con el botón «Nuevo».",
      creado: "Proveedor creado.", guardado: "Cambios guardados.", desactivado: "Proveedor desactivado.", reactivado: "Proveedor reactivado.",
      noExiste: "Este proveedor no existe.",
      desactivarAviso: "Dejará de aparecer para registrar compras nuevas. Sus compras anteriores se conservan, y puedes reactivarlo cuando quieras.",
    },
  },
  {
    ruta: "tiendas",
    titulo: "Tiendas",
    descripcion: "Los clientes a los que les entregas.",
    api: tiendasApi,
    buscarPlaceholder: "Buscar una tienda",
    campos: [
      { nombre: "nombre", etiqueta: "Nombre", max: 120, requerido: true, articulo: "el", autoComplete: "off", autoCapitalize: "words" },
      { nombre: "contacto", etiqueta: "Persona de contacto", max: 120, autoComplete: "off", autoCapitalize: "words", ayuda: "Opcional. Con quién se habla." },
      { nombre: "telefono", etiqueta: "Teléfono", max: 30, tipo: "telefono", inputMode: "tel", autoComplete: "off", ayuda: "Opcional. Ejemplo: 320 123 4567" },
      { nombre: "direccion", etiqueta: "Dirección", max: 255, multilinea: true, ayuda: "Opcional." },
    ],
    resumen: (item) => unir(item.contacto, item.telefono, item.direccion),
    textos: {
      nuevo: "Nueva tienda", editar: "Editar tienda",
      vacio: "Todavía no hay tiendas", vacioAyuda: "Crea la primera con el botón «Nueva».",
      creado: "Tienda creada.", guardado: "Cambios guardados.", desactivado: "Tienda desactivada.", reactivado: "Tienda reactivada.",
      noExiste: "Esta tienda no existe.",
      desactivarAviso: "Dejará de aparecer para crear pedidos nuevos. Sus pedidos y entregas anteriores se conservan, y puedes reactivarla cuando quieras.",
    },
    botonNuevo: "Nueva",
  },
];

export const catalogoPorRuta = (ruta) => CATALOGOS.find((c) => c.ruta === ruta);
