import { useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { IconoAtras } from "../../components/icons.jsx";
import Button from "../../components/ui/Button.jsx";
import { Badge } from "../../components/ui/Card.jsx";
import Confirmacion from "../../components/ui/Confirmacion.jsx";
import Field from "../../components/ui/Field.jsx";
import { Alert, EstadoError, Skeleton } from "../../components/ui/Feedback.jsx";
import { cambiosParaEditar, cuerpoParaCrear, mapearErrorServidor, validarFormulario, valoresIniciales } from "../../catalogos/validar.js";
import { useAsync } from "../../hooks/useAsync.js";
import { useTitulo } from "../../hooks/useTitulo.js";

/** Carga el registro (si se edita) y muestra el formulario. Sirve para productos, proveedores y tiendas. */
export default function CatalogoFormulario({ config, nuevo = false }) {
  const { id } = useParams();
  useTitulo(nuevo ? config.textos.nuevo : config.textos.editar);
  const idValido = nuevo || /^\d+$/.test(id ?? "");
  const cargado = useAsync((signal) => (nuevo || !idValido ? Promise.resolve(null) : config.api.obtener(id, { signal })), [config.ruta, id, nuevo]);
  const volver = (
    <Link to={`/catalogos/${config.ruta}`} className="volver">
      <IconoAtras width={20} height={20} /> {config.titulo}
    </Link>
  );

  if (!idValido || cargado.error?.status === 404) {
    return (
      <>
        {volver}
        <EstadoError error={{ message: config.textos.noExiste }} />
      </>
    );
  }
  if (cargado.error) {
    return (
      <>
        {volver}
        <EstadoError error={cargado.error} alReintentar={cargado.recargar} />
      </>
    );
  }
  if (!nuevo && !cargado.data) {
    return (
      <>
        {volver}
        <Skeleton lineas={4} />
      </>
    );
  }
  return (
    <>
      {volver}
      <Campos key={cargado.data?.id ?? "nuevo"} config={config} item={cargado.data} nuevo={nuevo} />
    </>
  );
}

function Campos({ config, item, nuevo }) {
  const navegar = useNavigate();
  const [valores, setValores] = useState(() => valoresIniciales(config, item));
  const [errores, setErrores] = useState({});
  const [errorGeneral, setErrorGeneral] = useState(null);
  const [aviso, setAviso] = useState(null);
  const [trabajando, setTrabajando] = useState(null); // "guardar" | "activo" | null
  const [confirmando, setConfirmando] = useState(false);
  const refs = useRef({});
  const volverALista = (mensaje) => navegar(`/catalogos/${config.ruta}`, { state: { aviso: mensaje } });
  const ocupado = trabajando !== null;

  function cambiar(nombre, valor) {
    setValores((v) => ({ ...v, [nombre]: valor }));
    if (errores[nombre]) setErrores((e) => ({ ...e, [nombre]: undefined })); // el error se quita al corregir
    setAviso(null);
  }

  function enfocarPrimerError(mapa) {
    const primero = config.campos.find((c) => mapa[c.nombre]);
    if (primero) refs.current[primero.nombre]?.focus();
  }

  /** Muestra el error del servidor junto al campo que corresponde (o arriba si es general). */
  function mostrarErrorDelServidor(error) {
    const { campos, general } = mapearErrorServidor(error, config);
    setErrores(campos);
    setErrorGeneral(general);
    enfocarPrimerError(campos);
  }

  async function guardar(evento) {
    evento.preventDefault();
    if (ocupado) return;
    setErrorGeneral(null);
    setAviso(null);
    const nuevos = validarFormulario(config, valores);
    setErrores(nuevos);
    if (Object.keys(nuevos).length) return enfocarPrimerError(nuevos);

    let cambios = null;
    if (!nuevo) {
      cambios = cambiosParaEditar(config, valores, item);
      if (!Object.keys(cambios).length) return setAviso("No hiciste ningún cambio.");
    }
    setTrabajando("guardar");
    try {
      if (nuevo) await config.api.crear(cuerpoParaCrear(config, valores));
      else await config.api.actualizar(item.id, cambios);
      volverALista(nuevo ? config.textos.creado : config.textos.guardado);
    } catch (error) {
      mostrarErrorDelServidor(error);
      setTrabajando(null);
    }
  }

  async function cambiarActivo(activo) {
    if (ocupado) return;
    setErrorGeneral(null);
    setTrabajando("activo");
    try {
      await config.api.actualizar(item.id, { activo });
      volverALista(activo ? config.textos.reactivado : config.textos.desactivado);
    } catch (error) {
      setConfirmando(false);
      setErrorGeneral(error.message);
      setTrabajando(null);
    }
  }

  const hayCambiosSinGuardar = !nuevo && Object.keys(cambiosParaEditar(config, valores, item)).length > 0;

  return (
    <div className="formulario">
      <div className="pagina__cabecera pagina__cabecera--fila">
        <h1>{nuevo ? config.textos.nuevo : config.textos.editar}</h1>
        {!nuevo && !item.activo && <Badge tono="neutro">Inactivo</Badge>}
      </div>

      {errorGeneral && <Alert tono="error">{errorGeneral}</Alert>}
      {aviso && <Alert tono="info">{aviso}</Alert>}

      <form onSubmit={guardar} noValidate>
        {config.campos.map((campo, indice) => (
          <Field
            key={campo.nombre}
            ref={(el) => (refs.current[campo.nombre] = el)}
            etiqueta={campo.etiqueta}
            name={campo.nombre}
            value={valores[campo.nombre]}
            onChange={(e) => cambiar(campo.nombre, e.target.value)}
            error={errores[campo.nombre]}
            ayuda={campo.ayuda}
            multilinea={campo.multilinea}
            inputMode={campo.inputMode}
            autoComplete={campo.autoComplete}
            autoCapitalize={campo.autoCapitalize}
            autoFocus={nuevo && indice === 0}
          />
        ))}
        <div className="formulario__acciones">
          <Button type="submit" cargando={trabajando === "guardar"} disabled={ocupado && trabajando !== "guardar"}>
            {nuevo ? "Crear" : "Guardar cambios"}
          </Button>
          <Link to={`/catalogos/${config.ruta}`} className="btn btn--fantasma" aria-disabled={ocupado || undefined}>
            Cancelar
          </Link>
        </div>
      </form>

      {!nuevo && (
        <section className="zona-estado" aria-label="Estado">
          {item.activo ? (
            confirmando ? (
              <Confirmacion
                titulo={`¿Desactivar «${item.nombre}»?`}
                textoConfirmar="Sí, desactivar"
                peligro
                alCancelar={() => setConfirmando(false)}
                alConfirmar={() => cambiarActivo(false)}
                cargando={trabajando === "activo"}
              >
                {config.textos.desactivarAviso}
                {hayCambiosSinGuardar && " Los cambios sin guardar de este formulario se descartarán."}
              </Confirmacion>
            ) : (
              <Button variante="secundario" onClick={() => setConfirmando(true)} disabled={ocupado}>
                Desactivar
              </Button>
            )
          ) : (
            <Button variante="secundario" onClick={() => cambiarActivo(true)} cargando={trabajando === "activo"} disabled={ocupado && trabajando !== "activo"}>
              Reactivar
            </Button>
          )}
        </section>
      )}
    </div>
  );
}
