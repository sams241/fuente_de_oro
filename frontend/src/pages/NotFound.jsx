import { Link } from "react-router-dom";
import { useTitulo } from "../hooks/useTitulo.js";

export default function NotFound() {
  useTitulo("Página no encontrada");
  return (
    <div className="estado-vacio">
      <h1>Esta página no existe</h1>
      <p>Puede que el enlace esté mal escrito.</p>
      <Link className="btn btn--primario" to="/">Ir al inicio</Link>
    </div>
  );
}
