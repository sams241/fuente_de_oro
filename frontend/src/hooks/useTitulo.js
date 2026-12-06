import { useEffect } from "react";

/** Pone el título de la pestaña ("Existencias · Fuente de Oro"): ayuda a orientarse y a los lectores de pantalla. */
export function useTitulo(titulo) {
  useEffect(() => {
    document.title = titulo ? `${titulo} · Fuente de Oro` : "Fuente de Oro";
  }, [titulo]);
}
