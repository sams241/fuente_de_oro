import { useEffect, useState } from "react";

/** true si el navegador cree que hay conexión (no garantiza que el servidor responda, pero avisa al usuario). */
export function useOnline() {
  const [enLinea, setEnLinea] = useState(() => (typeof navigator === "undefined" ? true : navigator.onLine));
  useEffect(() => {
    const alVolver = () => setEnLinea(true);
    const alPerder = () => setEnLinea(false);
    window.addEventListener("online", alVolver);
    window.addEventListener("offline", alPerder);
    return () => {
      window.removeEventListener("online", alVolver);
      window.removeEventListener("offline", alPerder);
    };
  }, []);
  return enLinea;
}
