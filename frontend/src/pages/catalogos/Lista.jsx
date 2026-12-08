import { useEffect, useId, useState } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { IconoAtras, IconoChevron, IconoMas } from "../../components/icons.jsx";
import Button from "../../components/ui/Button.jsx";
import { Badge } from "../../components/ui/Card.jsx";
import { Alert, EstadoError, EstadoVacio, Skeleton } from "../../components/ui/Feedback.jsx";
import Segmentado from "../../components/ui/Segmentado.jsx";
import { useDebounce } from "../../hooks/useDebounce.js";
import { useListaPaginada } from "../../hooks/useListaPaginada.js";
import { useTitulo } from "../../hooks/useTitulo.js";
import { formatearNumero, pluralizar } from "../../utils/format.js";

const ESTADOS = [
  { valor: "activos", etiqueta: "Activos" },
  { valor: "inactivos", etiqueta: "Inactivos" },
  { valor: "todos", etiqueta: "Todos" },
];
const FILTRO_ACTIVO = { activos: true, inactivos: false, todos: undefined };
const TAMANO_PAGINA = 20;

/** Lista de un catálogo (productos, proveedores o tiendas) con búsqueda, filtro por estado y "Ver más". */
export default function CatalogoLista({ config }) {
  useTitulo(config.titulo);
  const idBusqueda = useId();
  const ubicacion = useLocation();
  const navegar = useNavigate();
  const [params, setParams] = useSearchParams();
  const estadoUrl = params.get("estado");
  const estado = ESTADOS.some((e) => e.valor === estadoUrl) ? estadoUrl : "activos";
  const q = params.get("q") ?? "";

  // El mensaje que dejó el formulario ("Producto creado.") se muestra una vez y se borra del historial.
  const [aviso] = useState(ubicacion.state?.aviso ?? null);
  useEffect(() => {
    if (ubicacion.state?.aviso) navegar(ubicacion.pathname + ubicacion.search, { replace: true, state: null });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // La búsqueda y el filtro viven en la URL: al volver de editar se conservan.
  const [texto, setTexto] = useState(q);
  const textoRetrasado = useDebounce(texto, 350).trim();
  useEffect(() => {
    if (textoRetrasado === q) return;
    setParams((previos) => {
      const nuevos = new URLSearchParams(previos);
      if (textoRetrasado) nuevos.set("q", textoRetrasado);
      else nuevos.delete("q");
      return nuevos;
    }, { replace: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [textoRetrasado]);

  function cambiarEstado(valor) {
    setParams((previos) => {
      const nuevos = new URLSearchParams(previos);
      if (valor === "activos") nuevos.delete("estado");
      else nuevos.set("estado", valor);
      return nuevos;
    }, { replace: true });
  }

  const lista = useListaPaginada(
    (offset, signal) => config.api.listar({ activo: FILTRO_ACTIVO[estado], q: q || undefined, limit: TAMANO_PAGINA, offset }, { signal }),
    [config.ruta, estado, q],
  );

  const hayFiltros = estado !== "activos" || q !== "";
  const limpiarFiltros = () => {
    setTexto("");
    setParams({}, { replace: true });
  };

  return (
    <>
      <Link to="/catalogos" className="volver">
        <IconoAtras width={20} height={20} /> Catálogos
      </Link>
      <div className="pagina__cabecera pagina__cabecera--fila">
        <h1>{config.titulo}</h1>
        <Link to={`/catalogos/${config.ruta}/nuevo`} className="btn btn--primario">
          <IconoMas width={20} height={20} /> {config.botonNuevo ?? "Nuevo"}
        </Link>
      </div>

      {aviso && <Alert tono="exito">{aviso}</Alert>}

      <div className="herramientas">
        <div role="search" className="busqueda">
          <label htmlFor={idBusqueda} className="solo-lectores">{config.buscarPlaceholder}</label>
          <input
            id={idBusqueda}
            type="search"
            value={texto}
            onChange={(e) => setTexto(e.target.value)}
            placeholder={config.buscarPlaceholder}
            autoComplete="off"
            maxLength={config.campos[0].max}
          />
        </div>
        <Segmentado leyenda="Mostrar" nombre={`estado-${config.ruta}`} opciones={ESTADOS} valor={estado} alCambiar={cambiarEstado} />
      </div>

      {lista.error && <EstadoError error={lista.error} alReintentar={lista.reintentar} />}
      {lista.cargando && !lista.error && <Skeleton lineas={4} />}

      {!lista.cargando && !lista.error && (
        <>
          <p className="secundario cantidad" aria-live="polite">
            {formatearNumero(lista.total)} {pluralizar(lista.total, "resultado", "resultados")}
          </p>

          {lista.items.length === 0 ? (
            hayFiltros ? (
              <EstadoVacio titulo="No se encontró nada con esos filtros">
                Prueba con otra búsqueda o cambia entre Activos, Inactivos y Todos.
              </EstadoVacio>
            ) : (
              <EstadoVacio titulo={config.textos.vacio}>{config.textos.vacioAyuda}</EstadoVacio>
            )
          ) : (
            <ul className="filas">
              {lista.items.map((item) => (
                <li key={item.id}>
                  <Link to={`/catalogos/${config.ruta}/${item.id}`} className={`fila${item.activo ? "" : " fila--inactiva"}`}>
                    <span className="fila__texto">
                      <strong>{item.nombre}</strong>
                      {config.resumen(item) && <span className="secundario">{config.resumen(item)}</span>}
                    </span>
                    {!item.activo && <Badge tono="neutro">Inactivo</Badge>}
                    <IconoChevron aria-hidden="true" />
                  </Link>
                </li>
              ))}
            </ul>
          )}

          {lista.errorMas && <Alert tono="error">{lista.errorMas.message}</Alert>}
          {lista.items.length < lista.total && (
            <Button variante="secundario" className="btn--ancho" onClick={lista.verMas} cargando={lista.cargandoMas}>
              Ver más ({formatearNumero(lista.total - lista.items.length)} restantes)
            </Button>
          )}
        </>
      )}
    </>
  );
}
