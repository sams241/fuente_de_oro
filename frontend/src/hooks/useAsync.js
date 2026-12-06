import { useCallback, useEffect, useState } from "react";

/**
 * Ejecuta una función asíncrona (normalmente una llamada a la API) al montar y cada vez que cambian `deps`.
 * Devuelve { data, error, loading, actualizadoEn, recargar }.
 *  - Mientras se recarga se CONSERVAN los datos anteriores (la pantalla no se vacía).
 *  - Si se sale de la pantalla antes de que responda, la petición se cancela y el resultado se ignora.
 * `fn` recibe un AbortSignal: pásalo a la API (`fn = (signal) => existencias({ signal })`).
 */
export function useAsync(fn, deps = []) {
  const [estado, setEstado] = useState({ data: null, error: null, loading: true, actualizadoEn: null });
  const [version, setVersion] = useState(0);

  useEffect(() => {
    const controlador = new AbortController();
    setEstado((e) => ({ ...e, loading: true, error: null }));
    fn(controlador.signal)
      .then((data) => {
        if (!controlador.signal.aborted) setEstado({ data, error: null, loading: false, actualizadoEn: new Date() });
      })
      .catch((error) => {
        if (controlador.signal.aborted || error?.name === "AbortError") return;
        setEstado((e) => ({ ...e, error, loading: false }));
      });
    return () => controlador.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, version]);

  const recargar = useCallback(() => setVersion((v) => v + 1), []);
  return { ...estado, recargar };
}
