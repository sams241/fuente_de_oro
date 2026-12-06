import { existencias } from "../api/inventario.js";
import { Badge, Card } from "../components/ui/Card.jsx";
import { IconoRecargar } from "../components/icons.jsx";
import Button from "../components/ui/Button.jsx";
import { Alert, EstadoError, EstadoVacio, Skeleton } from "../components/ui/Feedback.jsx";
import { useAsync } from "../hooks/useAsync.js";
import { useTitulo } from "../hooks/useTitulo.js";
import { formatearHora, formatearNumero } from "../utils/format.js";

function Saldo({ ubicacion, bolsas }) {
  const negativo = bolsas < 0;
  return (
    <div className={`saldo${negativo ? " saldo--negativo" : ""}`}>
      <dt>{ubicacion}</dt>
      <dd>
        {formatearNumero(bolsas)}
        {negativo && <span className="saldo__marca"> ⚠ negativo</span>}
      </dd>
    </div>
  );
}

export default function Existencias() {
  useTitulo("Existencias");
  const datos = useAsync((signal) => existencias({ signal }), []);
  const { data, error, loading, actualizadoEn, recargar } = datos;
  const hayNegativos = data?.items.some((i) => i.por_ubicacion.some((u) => u.bolsas < 0));

  return (
    <>
      <div className="pagina__cabecera pagina__cabecera--fila">
        <div>
          <h1>Existencias</h1>
          {actualizadoEn && <p className="secundario">Actualizado a las {formatearHora(actualizadoEn)}</p>}
        </div>
        <Button variante="secundario" onClick={recargar} cargando={loading && !!data} aria-label="Actualizar existencias">
          {!(loading && data) && <IconoRecargar width={18} height={18} aria-hidden="true" />}
          Actualizar
        </Button>
      </div>

      {error && data && <Alert tono="error">{error.message} Lo que ves puede estar desactualizado.</Alert>}
      {error && !data && <EstadoError error={error} alReintentar={recargar} />}
      {!data && !error && <Skeleton lineas={4} />}

      {data && (
        <>
          <dl className="totales">
            {data.totales_por_ubicacion.map((u) => (
              <div key={u.ubicacion_id}>
                <dt>{u.ubicacion}</dt>
                <dd className={u.bolsas < 0 ? "negativo" : undefined}>{formatearNumero(u.bolsas)}</dd>
              </div>
            ))}
            <div className="totales__total">
              <dt>Total</dt>
              <dd>{formatearNumero(data.total_general)}</dd>
            </div>
          </dl>

          {hayNegativos && (
            <Alert tono="aviso" titulo="Hay saldos negativos">
              Se registró una salida mayor que lo que había. Para corregirlo, registra la compra o el traslado que falta.
            </Alert>
          )}

          {data.items.length === 0 ? (
            <EstadoVacio titulo="Todavía no hay productos">Crea los productos para empezar a ver sus existencias.</EstadoVacio>
          ) : (
            <ul className="productos">
              {data.items.map((p) => (
                <li key={p.producto_id}>
                  <Card className="producto">
                    <div className="producto__cabecera">
                      <h2>{p.producto}</h2>
                      {!p.activo && <Badge tono="neutro">Inactivo</Badge>}
                    </div>
                    <dl className="saldos">
                      {p.por_ubicacion.map((u) => (
                        <Saldo key={u.ubicacion_id} ubicacion={u.ubicacion} bolsas={u.bolsas} />
                      ))}
                      <div className="saldo saldo--total">
                        <dt>Total</dt>
                        <dd>{formatearNumero(p.total)}</dd>
                      </div>
                    </dl>
                  </Card>
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </>
  );
}
