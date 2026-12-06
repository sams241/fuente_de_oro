/** Formato para mostrar datos del backend en español de Colombia. */

const dinero = new Intl.NumberFormat("es-CO", {
  style: "currency", currency: "COP", minimumFractionDigits: 0, maximumFractionDigits: 2,
});
const numero = new Intl.NumberFormat("es-CO");

/** 20000 -> "$ 20.000"; 19999.99 -> "$ 19.999,99" (los centavos solo aparecen si existen). */
export const formatearDinero = (valor) => dinero.format(valor ?? 0);

/** 1234 -> "1.234"; los negativos usan el signo menos normal. */
export const formatearNumero = (valor) => numero.format(valor ?? 0);

export const pluralizar = (cantidad, singular, plural) => (Math.abs(cantidad) === 1 ? singular : plural);

/** "2 bolsas", "1 bolsa", "-10 bolsas". */
export const formatearBolsas = (cantidad) => `${formatearNumero(cantidad)} ${pluralizar(cantidad, "bolsa", "bolsas")}`;

/**
 * Las fechas de negocio del backend ("2026-12-04") son días de Colombia, sin hora. Se interpretan al mediodía local
 * para que ninguna zona horaria las corra un día (new Date("2026-12-04") las leería como UTC y mostraría el 3).
 */
function dia(fechaIso) {
  const [a, m, d] = fechaIso.split("-").map(Number);
  return new Date(a, m - 1, d, 12);
}

export const formatearFecha = (fechaIso) =>
  new Intl.DateTimeFormat("es-CO", { day: "numeric", month: "short", year: "numeric" }).format(dia(fechaIso));

export const formatearFechaLarga = (fecha) =>
  new Intl.DateTimeFormat("es-CO", { weekday: "long", day: "numeric", month: "long" }).format(fecha);

export const nombreDelMes = (fechaIso) => new Intl.DateTimeFormat("es-CO", { month: "long" }).format(dia(fechaIso));

/** Instantes del backend (UTC con "Z") -> hora de Colombia. */
export const formatearFechaHora = (instanteIso) =>
  new Intl.DateTimeFormat("es-CO", {
    timeZone: "America/Bogota", day: "numeric", month: "short", hour: "numeric", minute: "2-digit",
  }).format(new Date(instanteIso));

export const formatearHora = (fecha) =>
  new Intl.DateTimeFormat("es-CO", { hour: "numeric", minute: "2-digit" }).format(fecha);
