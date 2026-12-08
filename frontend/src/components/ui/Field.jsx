import { useId } from "react";

/**
 * Campo de formulario accesible: etiqueta SIEMPRE visible (no solo placeholder), ayuda y error enlazados con
 * aria-describedby, y el error se anuncia. `accion` es un botón opcional al lado del campo (p. ej. "Mostrar").
 * `multilinea` lo convierte en un área de texto (direcciones, descripciones).
 */
export default function Field({ etiqueta, error, ayuda, accion, multilinea = false, className = "", ...entrada }) {
  const id = useId();
  const idAyuda = ayuda ? `${id}-ayuda` : null;
  const idError = error ? `${id}-error` : null;
  const propiedades = {
    id,
    "aria-invalid": error ? true : undefined,
    "aria-describedby": [idAyuda, idError].filter(Boolean).join(" ") || undefined,
    ...entrada,
  };
  return (
    <div className={`campo${error ? " campo--error" : ""} ${className}`.trim()}>
      <label htmlFor={id}>{etiqueta}</label>
      <div className="campo__fila">
        {multilinea ? <textarea rows={2} {...propiedades} /> : <input {...propiedades} />}
        {accion}
      </div>
      {ayuda && <p id={idAyuda} className="campo__ayuda">{ayuda}</p>}
      {error && <p id={idError} className="campo__error" role="alert">{error}</p>}
    </div>
  );
}
