/**
 * Selector de una opción entre pocas (p. ej. Activos / Inactivos / Todos), hecho con radios nativos:
 * el teclado (flechas) y los lectores de pantalla funcionan sin código extra.
 */
export default function Segmentado({ leyenda, nombre, opciones, valor, alCambiar }) {
  return (
    <fieldset className="segmentado">
      <legend className="solo-lectores">{leyenda}</legend>
      {opciones.map((o) => (
        <label key={o.valor} className={`segmentado__opcion${valor === o.valor ? " segmentado__opcion--activa" : ""}`}>
          <input type="radio" name={nombre} value={o.valor} checked={valor === o.valor} onChange={() => alCambiar(o.valor)} />
          <span>{o.etiqueta}</span>
        </label>
      ))}
    </fieldset>
  );
}
