import { Link } from "react-router-dom";
import { IconoChevron } from "../../components/icons.jsx";
import { CATALOGOS } from "../../catalogos/config.js";
import { useTitulo } from "../../hooks/useTitulo.js";

export default function CatalogosHub() {
  useTitulo("Catálogos");
  return (
    <>
      <div className="pagina__cabecera">
        <h1>Catálogos</h1>
        <p className="secundario">Los datos base que usas en compras, pedidos y entregas.</p>
      </div>
      <ul className="enlaces-grandes">
        {CATALOGOS.map((c) => (
          <li key={c.ruta}>
            <Link to={`/catalogos/${c.ruta}`} className="enlace-grande">
              <span>
                <strong>{c.titulo}</strong>
                <span className="secundario">{c.descripcion}</span>
              </span>
              <IconoChevron aria-hidden="true" />
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}
