export function Card({ titulo, accion, children, className = "", ...resto }) {
  return (
    <section className={`tarjeta ${className}`.trim()} {...resto}>
      {(titulo || accion) && (
        <header className="tarjeta__cabecera">
          {titulo && <h2>{titulo}</h2>}
          {accion}
        </header>
      )}
      {children}
    </section>
  );
}

/** Etiqueta corta de estado. El significado va SIEMPRE en el texto, nunca solo en el color. tono: "neutro"|"exito"|"aviso"|"error" */
export function Badge({ tono = "neutro", children }) {
  return <span className={`insignia insignia--${tono}`}>{children}</span>;
}
