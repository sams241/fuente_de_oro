import { useEffect, useId, useRef } from "react";
import Button from "./Button.jsx";

/**
 * Confirmación EN LA PÁGINA (sin ventana emergente): más simple y segura en el celular. El foco empieza en "Cancelar":
 * una acción que cambia datos nunca debe quedar a un Enter de distancia por accidente.
 */
export default function Confirmacion({ titulo, children, textoConfirmar, alConfirmar, alCancelar, cargando = false, peligro = false }) {
  const id = useId();
  const refCancelar = useRef(null);
  const refPanel = useRef(null);
  useEffect(() => {
    // Todo el panel (texto y los dos botones) a la vista, no solo el botón enfocado; el foco no provoca otro desplazamiento.
    refCancelar.current?.focus({ preventScroll: true });
    refPanel.current?.scrollIntoView?.({ block: "center" });
  }, []);
  return (
    <div ref={refPanel} className="confirmacion" role="alertdialog" aria-labelledby={`${id}-t`} aria-describedby={`${id}-d`}>
      <strong id={`${id}-t`}>{titulo}</strong>
      <p id={`${id}-d`}>{children}</p>
      <div className="confirmacion__acciones">
        <Button ref={refCancelar} variante="secundario" onClick={alCancelar} disabled={cargando}>
          Cancelar
        </Button>
        <Button variante={peligro ? "peligro" : "primario"} onClick={alConfirmar} cargando={cargando}>
          {textoConfirmar}
        </Button>
      </div>
    </div>
  );
}
