/**
 * Dónde se guarda la sesión en el navegador. Está aislado en este archivo para poder cambiarlo en un solo lugar.
 *
 * Decisión: localStorage. La sesión dura 12 h y se usa desde el celular, donde el navegador cierra las pestañas todo el
 * tiempo: con sessionStorage habría que iniciar sesión a cada rato. El riesgo (que un script malicioso lo lea, XSS) se
 * reduce no usando dangerouslySetInnerHTML, no cargando scripts de terceros y, al desplegar, con una política CSP.
 */
const CLAVE = "fuente-de-oro.sesion";

export function guardarSesion({ token, expiraEn, usuario }) {
  try {
    localStorage.setItem(CLAVE, JSON.stringify({ token, expiraEn, usuario }));
  } catch {
    // Modo privado o almacenamiento lleno: la sesión funciona mientras la pestaña siga abierta.
  }
}

/** Devuelve { token, expiraEn, usuario } o null si no hay sesión, está dañada o ya venció. */
export function leerSesion(ahora = Date.now()) {
  try {
    const crudo = localStorage.getItem(CLAVE);
    if (!crudo) return null;
    const sesion = JSON.parse(crudo);
    if (!sesion?.token || typeof sesion.expiraEn !== "number" || sesion.expiraEn <= ahora) {
      borrarSesion();
      return null;
    }
    return sesion;
  } catch {
    return null;
  }
}

export function borrarSesion() {
  try {
    localStorage.removeItem(CLAVE);
  } catch {
    // nada que hacer
  }
}
