import { describe, expect, it } from "vitest";
import { ApiError } from "../api/client.js";
import { CATALOGOS, catalogoPorRuta } from "./config.js";
import { cambiosParaEditar, cuerpoParaCrear, mapearErrorServidor, validarCampo, validarFormulario, valoresIniciales } from "./validar.js";

const productos = catalogoPorRuta("productos");
const tiendas = catalogoPorRuta("tiendas");
const nombre = productos.campos.find((c) => c.nombre === "nombre");
const telefono = tiendas.campos.find((c) => c.nombre === "telefono");

describe("validarCampo", () => {
  it("el nombre es obligatorio y se ignoran los espacios", () => {
    expect(validarCampo(nombre, "")).toBe("Escribe el nombre.");
    expect(validarCampo(nombre, "    ")).toBe("Escribe el nombre.");
    expect(validarCampo(nombre, "  Primera  ")).toBeNull();
  });

  it("respeta el máximo de cada campo (debe coincidir con el backend)", () => {
    expect(validarCampo(nombre, "x".repeat(50))).toBeNull();
    expect(validarCampo(nombre, "x".repeat(51))).toBe("Máximo 50 caracteres (llevas 51).");
    expect(validarCampo(catalogoPorRuta("tiendas").campos[0], "x".repeat(121))).toMatch(/Máximo 120/);
  });

  it("los campos opcionales pueden quedar vacíos", () => {
    expect(validarCampo(telefono, "")).toBeNull();
    expect(validarCampo(productos.campos[1], "")).toBeNull();
  });

  it.each(["3203200581", "+57 320 320 0581", "(601) 555-1234", "601.555.1234"])("acepta el teléfono %s", (t) => {
    expect(validarCampo(telefono, t)).toBeNull();
  });

  it.each([["abc", /solo puede tener números/], ["320-ABC-0581", /solo puede tener números/], ["12345", /entre 7 y 15/], ["1".repeat(16), /entre 7 y 15/]])(
    "rechaza el teléfono %s", (t, mensaje) => {
      expect(validarCampo(telefono, t)).toMatch(mensaje);
    });
});

describe("armado de cuerpos", () => {
  it("validarFormulario devuelve solo los campos con error", () => {
    expect(validarFormulario(tiendas, { nombre: "", contacto: "Marta", telefono: "abc", direccion: "" })).toEqual({
      nombre: "Escribe el nombre.", telefono: expect.stringMatching(/solo puede tener/),
    });
  });

  it("valoresIniciales usa cadenas vacías para lo que no existe (los campos nunca son null)", () => {
    expect(valoresIniciales(tiendas, { nombre: "A", contacto: null, telefono: undefined })).toEqual({ nombre: "A", contacto: "", telefono: "", direccion: "" });
    expect(valoresIniciales(tiendas, undefined)).toEqual({ nombre: "", contacto: "", telefono: "", direccion: "" });
  });

  it("cuerpoParaCrear envía solo lo escrito, sin espacios sobrantes", () => {
    expect(cuerpoParaCrear(tiendas, { nombre: "  Tienda A  ", contacto: "", telefono: " 320 123 4567 ", direccion: "   " })).toEqual({
      nombre: "Tienda A", telefono: "320 123 4567",
    });
  });

  it("cambiosParaEditar envía solo lo que cambió y usa null para lo que se vació", () => {
    const original = { nombre: "Tienda A", contacto: "Marta", telefono: "3201234567", direccion: null };
    expect(cambiosParaEditar(tiendas, { nombre: "Tienda A", contacto: "Marta", telefono: "3201234567", direccion: "" }, original)).toEqual({});
    expect(cambiosParaEditar(tiendas, { nombre: "Tienda B", contacto: "Marta", telefono: "3201234567", direccion: "" }, original)).toEqual({ nombre: "Tienda B" });
    expect(cambiosParaEditar(tiendas, { nombre: "Tienda A", contacto: "", telefono: "3201234567", direccion: "Calle 1" }, original)).toEqual({ contacto: null, direccion: "Calle 1" });
    // agregar y quitar espacios no cuenta como cambio
    expect(cambiosParaEditar(tiendas, { nombre: " Tienda A ", contacto: "Marta ", telefono: "3201234567", direccion: " " }, original)).toEqual({});
  });
});

describe("mapearErrorServidor", () => {
  const error = (code, message, details = null, status = 422) => new ApiError({ status, code, message, details });

  it("un nombre duplicado se muestra junto al campo nombre", () => {
    expect(mapearErrorServidor(error("duplicate_name", "Ya existe un producto con ese nombre.", null, 409), productos)).toEqual({
      campos: { nombre: "Ya existe un producto con ese nombre." }, general: null,
    });
  });

  it("los errores de validación van al campo que corresponde y se limpia el prefijo de Pydantic", () => {
    const r = mapearErrorServidor(error("validation_error", "Los datos enviados no son válidos.", [
      { campo: "body.telefono", mensaje: "Value error, El teléfono debe tener entre 7 y 15 dígitos", tipo: "value_error" },
      { campo: "body.nombre", mensaje: "String should have at most 50 characters", tipo: "string_too_long" },
    ]), tiendas);
    expect(r.campos).toEqual({ telefono: "El teléfono debe tener entre 7 y 15 dígitos", nombre: "El texto es demasiado largo." });
    expect(r.general).toBeNull();
  });

  it("un campo desconocido o un error de otro tipo queda como mensaje general", () => {
    expect(mapearErrorServidor(error("validation_error", "Datos no válidos.", [{ campo: "body.otro", mensaje: "Extra inputs are not permitted", tipo: "extra_forbidden" }]), productos).general).toBe("Extra inputs are not permitted");
    expect(mapearErrorServidor(error("internal_error", "Ocurrió un error interno.", null, 500), productos)).toEqual({ campos: {}, general: "Ocurrió un error interno." });
    expect(mapearErrorServidor(error("network_error", "No se pudo conectar."), productos).general).toBe("No se pudo conectar.");
  });
});

describe("configuración de catálogos", () => {
  it("cada catálogo tiene lo necesario para que las pantallas genéricas funcionen", () => {
    expect(CATALOGOS.map((c) => c.ruta)).toEqual(["productos", "proveedores", "tiendas"]);
    for (const c of CATALOGOS) {
      expect(c.campos[0]).toMatchObject({ nombre: "nombre", requerido: true });
      for (const clave of ["nuevo", "editar", "vacio", "creado", "guardado", "desactivado", "reactivado", "noExiste", "desactivarAviso"]) expect(c.textos[clave], `${c.ruta}.${clave}`).toBeTruthy();
      expect(typeof c.resumen({ nombre: "x" })).toBe("string");
    }
  });

  it("los límites coinciden con el backend (productos 50, proveedores y tiendas 120)", () => {
    expect(productos.campos[0].max).toBe(50);
    expect(catalogoPorRuta("proveedores").campos[0].max).toBe(120);
    expect(tiendas.campos[0].max).toBe(120);
  });
});
