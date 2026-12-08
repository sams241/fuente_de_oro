import { useEffect, useState } from "react";

/** Devuelve `valor` solo después de que deje de cambiar durante `retardoMs` (para no consultar en cada tecla). */
export function useDebounce(valor, retardoMs = 350) {
  const [retrasado, setRetrasado] = useState(valor);
  useEffect(() => {
    const temporizador = setTimeout(() => setRetrasado(valor), retardoMs);
    return () => clearTimeout(temporizador);
  }, [valor, retardoMs]);
  return retrasado;
}
