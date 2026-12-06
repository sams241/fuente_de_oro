import Spinner from "./Spinner.jsx";

/**
 * Botón con objetivo táctil de 48 px de alto como mínimo.
 * variante: "primario" | "secundario" | "fantasma" | "peligro". `cargando` lo deshabilita y muestra el progreso
 * (así un doble toque no envía dos veces).
 */
export default function Button({ variante = "primario", cargando = false, type = "button", className = "", disabled, children, ...resto }) {
  return (
    <button
      type={type}
      className={`btn btn--${variante} ${className}`.trim()}
      disabled={disabled || cargando}
      aria-busy={cargando || undefined}
      {...resto}
    >
      {cargando && <Spinner pequeno />}
      <span>{children}</span>
    </button>
  );
}
