/**
 * Validación de los formularios de catálogo. Replica las reglas del backend (longitudes, teléfono) con mensajes
 * en español, para que el usuario se entere al instante y no después de un viaje al servidor.
 * El backend sigue siendo la autoridad: si discrepa, sus errores también se muestran (ver mapearErrorServidor).
 */

const TELEFONO_PERMITIDO = /^[0-9+()\-. ]+$/;

/** Devuelve el mensaje de error del campo, o null si es válido. */
export function validarCampo(campo, valorCrudo) {
  const valor = (valorCrudo ?? "").trim();
  if (!valor) return campo.requerido ? `Escribe ${campo.articulo ?? "el"} ${campo.etiqueta.toLowerCase()}.` : null;
  if (valor.length > campo.max) return `Máximo ${campo.max} caracteres (llevas ${valor.length}).`;
  if (campo.tipo === "telefono") {
    if (!TELEFONO_PERMITIDO.test(valor)) return "El teléfono solo puede tener números, espacios y los signos + ( ) - .";
    const digitos = valor.replace(/\D/g, "").length;
    if (digitos < 7 || digitos > 15) return "El teléfono debe tener entre 7 y 15 dígitos.";
  }
  return null;
}

/** { nombre: "Escribe el nombre." } solo con los campos que tienen error. */
export function validarFormulario(config, valores) {
  const errores = {};
  for (const campo of config.campos) {
    const mensaje = validarCampo(campo, valores[campo.nombre]);
    if (mensaje) errores[campo.nombre] = mensaje;
  }
  return errores;
}

export function valoresIniciales(config, item) {
  return Object.fromEntries(config.campos.map((c) => [c.nombre, item?.[c.nombre] ?? ""]));
}

/** Para crear: solo los campos con contenido (el backend guarda vacío como nulo, pero así el cuerpo es más limpio). */
export function cuerpoParaCrear(config, valores) {
  const cuerpo = {};
  for (const campo of config.campos) {
    const valor = (valores[campo.nombre] ?? "").trim();
    if (valor) cuerpo[campo.nombre] = valor;
  }
  return cuerpo;
}

/** Para editar: solo lo que cambió. Un campo opcional que se vació se envía como null (así el backend lo borra). */
export function cambiosParaEditar(config, valores, original) {
  const cambios = {};
  for (const campo of config.campos) {
    const nuevo = (valores[campo.nombre] ?? "").trim() || null;
    const anterior = (original?.[campo.nombre] ?? "").trim() || null;
    if (nuevo !== anterior) cambios[campo.nombre] = nuevo;
  }
  return cambios;
}

const MENSAJES_POR_TIPO = {
  string_too_long: "El texto es demasiado largo.",
  string_too_short: "Este campo es obligatorio.",
  missing: "Este campo es obligatorio.",
  string_type: "Escribe un texto válido.",
};

/**
 * Traduce un ApiError del backend a { campos: { nombre: "mensaje" }, general: "mensaje" | null } para mostrarlo
 * junto al campo que corresponde.
 */
export function mapearErrorServidor(error, config) {
  const nombresDeCampos = new Set(config.campos.map((c) => c.nombre));
  const resultado = { campos: {}, general: null };

  if (error.code === "duplicate_name") {
    resultado.campos.nombre = error.message;
  } else if (error.code === "validation_error" && Array.isArray(error.details)) {
    for (const detalle of error.details) {
      const campo = String(detalle.campo ?? "").split(".").pop();
      const mensaje = MENSAJES_POR_TIPO[detalle.tipo] ?? String(detalle.mensaje ?? "").replace(/^Value error,\s*/, "");
      if (nombresDeCampos.has(campo)) resultado.campos[campo] ??= mensaje;
      else resultado.general ??= mensaje || error.message;
    }
  }
  if (!Object.keys(resultado.campos).length && !resultado.general) resultado.general = error.message;
  return resultado;
}
