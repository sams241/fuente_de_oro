import { useCallback, useEffect, useRef, useState } from "react";

/**
 * Lista con "Ver más". `cargarPagina(offset, signal)` debe devolver { items, total }.
 * Cuando cambian `deps` (búsqueda, filtros) se reinicia desde la primera página.
 *  - Mientras llega la primera página `cargando` es true.
 *  - Un error al pedir "Ver más" no borra lo ya cargado (`errorMas`).
 */
const VACIO = { items: [], total: 0, cargando: true, cargandoMas: false, error: null, errorMas: null };

export function useListaPaginada(cargarPagina, deps) {
  const [estado, setEstado] = useState(VACIO);
  const [version, setVersion] = useState(0);
  const estadoRef = useRef(estado);
  estadoRef.current = estado;
  const controlador = useRef(null);
  const cargarRef = useRef(cargarPagina);
  cargarRef.current = cargarPagina;

  useEffect(() => {
    const c = new AbortController();
    controlador.current = c;
    setEstado(VACIO);
    cargarRef.current(0, c.signal)
      .then(({ items, total }) => !c.signal.aborted && setEstado({ ...VACIO, items, total, cargando: false }))
      .catch((error) => {
        if (c.signal.aborted || error?.name === "AbortError") return;
        setEstado((e) => ({ ...e, cargando: false, error }));
      });
    return () => c.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, version]);

  const verMas = useCallback(() => {
    const actual = estadoRef.current;
    const c = controlador.current;
    if (!c || actual.cargando || actual.cargandoMas || actual.items.length >= actual.total) return;
    setEstado((e) => ({ ...e, cargandoMas: true, errorMas: null }));
    // La petición se lanza FUERA de la función de actualización (esa función debe ser pura: React puede ejecutarla dos veces).
    cargarRef.current(actual.items.length, c.signal)
      .then(({ items, total }) => {
        if (c.signal.aborted) return;
        setEstado((e) => {
          const conocidos = new Set(e.items.map((i) => i.id));
          return { ...e, items: [...e.items, ...items.filter((i) => !conocidos.has(i.id))], total, cargandoMas: false };
        });
      })
      .catch((error) => {
        if (c.signal.aborted || error?.name === "AbortError") return;
        setEstado((e) => ({ ...e, cargandoMas: false, errorMas: error }));
      });
  }, []);

  const reintentar = useCallback(() => setVersion((v) => v + 1), []);
  return { ...estado, verMas, reintentar };
}
