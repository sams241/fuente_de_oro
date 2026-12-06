import { IconoAlerta, IconoSinConexion } from "../icons.jsx";
import Button from "./Button.jsx";
import Spinner from "./Spinner.jsx";

/** Pantalla completa de espera (al abrir la sesión). */
export function PantallaDeCarga({ texto = "Cargando…" }) {
  return (
    <div className="pantalla-carga" role="status">
      <Spinner />
      <p>{texto}</p>
    </div>
  );
}

/** Mensaje destacado. tono: "info" | "aviso" | "error" | "exito". Los errores se anuncian de inmediato a lectores de pantalla. */
export function Alert({ tono = "info", titulo, children, accion }) {
  return (
    <div className={`alerta alerta--${tono}`} role={tono === "error" ? "alert" : "status"}>
      {(tono === "error" || tono === "aviso") && <IconoAlerta className="alerta__icono" />}
      <div className="alerta__texto">
        {titulo && <strong>{titulo}</strong>}
        {children && <p>{children}</p>}
      </div>
      {accion}
    </div>
  );
}

/** Bloque gris animado que ocupa el lugar del contenido mientras llega (el usuario ve la forma de lo que viene). */
export function Skeleton({ lineas = 3 }) {
  return (
    <div className="skeleton" role="status" aria-label="Cargando">
      {Array.from({ length: lineas }, (_, i) => (
        <span key={i} className="skeleton__linea" style={{ width: `${90 - i * 15}%` }} />
      ))}
    </div>
  );
}

export function EstadoVacio({ titulo, children }) {
  return (
    <div className="estado-vacio">
      <strong>{titulo}</strong>
      {children && <p>{children}</p>}
    </div>
  );
}

/** Error de carga con salida clara: qué pasó y un botón para reintentar. */
export function EstadoError({ error, alReintentar }) {
  const sinConexion = error?.code === "network_error";
  return (
    <div className="estado-error" role="alert">
      {sinConexion ? <IconoSinConexion className="estado-error__icono" /> : <IconoAlerta className="estado-error__icono" />}
      <p>{error?.message ?? "No se pudo cargar la información."}</p>
      {alReintentar && (
        <Button variante="secundario" onClick={alReintentar}>
          Reintentar
        </Button>
      )}
    </div>
  );
}

/** Franja fija cuando el navegador detecta que no hay internet. */
export function BannerSinConexion() {
  return (
    <div className="banner-sin-conexion" role="status">
      <IconoSinConexion width={18} height={18} />
      <span>Sin conexión a internet. Lo que veas puede estar desactualizado.</span>
    </div>
  );
}
