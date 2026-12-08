import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";
import { IconoCajas, IconoCatalogos, IconoInicio, IconoSalir, Logo } from "../components/icons.jsx";
import { BannerSinConexion } from "../components/ui/Feedback.jsx";
import { useOnline } from "../hooks/useOnline.js";

// Solo se listan pantallas que EXISTEN: ningún enlace lleva a una página vacía. Las demás se suman en cada entrega.
const SECCIONES = [
  { a: "/", etiqueta: "Inicio", Icono: IconoInicio, exacta: true },
  { a: "/existencias", etiqueta: "Existencias", Icono: IconoCajas },
  { a: "/catalogos", etiqueta: "Catálogos", Icono: IconoCatalogos },
];

/**
 * Marco de toda la app. En el celular la navegación va ABAJO, al alcance del pulgar; en pantallas grandes pasa a
 * una barra lateral. Es el mismo <nav>: solo cambia el CSS.
 */
export default function AppLayout() {
  const { usuario, cerrarSesion } = useAuth();
  const enLinea = useOnline();
  return (
    <div className="app">
      <a className="saltar" href="#contenido">Saltar al contenido</a>
      <header className="app__cabecera">
        <div className="marca">
          <Logo tamano={34} />
          <span>Fuente de Oro</span>
        </div>
        <div className="app__usuario">
          {usuario && <span className="app__nombre">{usuario}</span>}
          <button type="button" className="btn btn--fantasma btn--compacto" onClick={() => cerrarSesion()}>
            <IconoSalir width={20} height={20} />
            {/* El texto existe siempre (nombre accesible = texto visible, para quien usa voz); en el celular solo se ve el icono. */}
            <span className="app__salir-texto">Salir</span>
          </button>
        </div>
      </header>
      {!enLinea && <BannerSinConexion />}
      <nav className="app__nav" aria-label="Principal">
        {SECCIONES.map(({ a, etiqueta, Icono, exacta }) => (
          <NavLink key={a} to={a} end={exacta} className="app__enlace">
            <Icono />
            <span>{etiqueta}</span>
          </NavLink>
        ))}
      </nav>
      <main id="contenido" className="app__contenido" tabIndex={-1}>
        <Outlet />
      </main>
    </div>
  );
}
