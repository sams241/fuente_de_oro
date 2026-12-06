import { Link } from "react-router-dom";
import { existencias, saldosNegativos } from "../api/inventario.js";
import { listarPedidos } from "../api/pedidos.js";
import { ventas } from "../api/reportes.js";
import { useAuth } from "../auth/AuthContext.jsx";
import { Badge, Card } from "../components/ui/Card.jsx";
import { Alert, EstadoError, EstadoVacio, Skeleton } from "../components/ui/Feedback.jsx";
import { useAsync } from "../hooks/useAsync.js";
import { useTitulo } from "../hooks/useTitulo.js";
import {
  formatearBolsas, formatearDinero, formatearFecha, formatearFechaLarga, formatearNumero, nombreDelMes, pluralizar,
} from "../utils/format.js";

/** Contenido de una tarjeta que depende de una llamada: cargando -> error con reintento -> datos. */
function Cargando({ pedido, filas = 3, children }) {
  if (pedido.error && !pedido.data) return <EstadoError error={pedido.error} alReintentar={pedido.recargar} />;
  if (!pedido.data) return <Skeleton lineas={filas} />;
  return children(pedido.data);
}

function AvisoDeSaldosNegativos() {
  const negativos = useAsync((signal) => saldosNegativos({ signal }), []);
  if (!negativos.data?.length) return null; // sin problemas, no hay nada que decir (y si falla, las demás tarjetas ya avisan)
  const n = negativos.data.length;
  return (
    <Alert
      tono="aviso"
      titulo={`${n} ${pluralizar(n, "saldo negativo", "saldos negativos")} por corregir`}
      accion={<Link className="btn btn--secundario btn--compacto" to="/existencias">Ver existencias</Link>}
    >
      El inventario registrado es menor que lo que ya salió. Revisa las compras y los traslados pendientes de registrar.
    </Alert>
  );
}

function ResumenExistencias() {
  const datos = useAsync((signal) => existencias({ signal }), []);
  return (
    <Card titulo="Existencias" accion={<Link to="/existencias">Ver detalle</Link>}>
      <Cargando pedido={datos} filas={2}>
        {(d) => (
          <>
            <dl className="resumen">
              {d.totales_por_ubicacion.map((u) => (
                <div key={u.ubicacion_id}>
                  <dt>{u.ubicacion}</dt>
                  <dd className={u.bolsas < 0 ? "negativo" : undefined}>{formatearNumero(u.bolsas)}</dd>
                </div>
              ))}
              <div className="resumen__total">
                <dt>Total</dt>
                <dd>{formatearNumero(d.total_general)}</dd>
              </div>
            </dl>
            <p className="tarjeta__nota">bolsas en total</p>
          </>
        )}
      </Cargando>
    </Card>
  );
}

function PedidosAbiertos() {
  const datos = useAsync((signal) => listarPedidos({ estado: "ABIERTO", limit: 5 }, { signal }), []);
  return (
    <Card titulo="Pedidos abiertos">
      <Cargando pedido={datos}>
        {(d) =>
          d.items.length === 0 ? (
            <EstadoVacio titulo="No hay pedidos abiertos">Cuando una tienda haga un pedido, aparecerá aquí.</EstadoVacio>
          ) : (
            <>
              <ul className="lista">
                {d.items.map((p) => (
                  <li key={p.id} className="lista__item">
                    <div>
                      <strong>{p.tienda}</strong>
                      <span className="secundario">Pedido del {formatearFecha(p.fecha)}</span>
                    </div>
                    <div className="lista__derecha">
                      {p.bolsas_pendientes > 0 ? (
                        <Badge tono="aviso">Faltan {formatearBolsas(p.bolsas_pendientes)}</Badge>
                      ) : (
                        <Badge tono="exito">Completo: falta cerrarlo</Badge>
                      )}
                      <span className="secundario">
                        {formatearNumero(p.bolsas_entregadas)} de {formatearNumero(p.bolsas_solicitadas)}
                      </span>
                    </div>
                  </li>
                ))}
              </ul>
              {d.total > d.items.length && (
                <p className="tarjeta__nota">Y {d.total - d.items.length} más.</p>
              )}
            </>
          )
        }
      </Cargando>
    </Card>
  );
}

function VentasDelMes() {
  const datos = useAsync((signal) => ventas({}, { signal }), []);
  return (
    <Card titulo={datos.data ? `Ventas de ${nombreDelMes(datos.data.hasta)}` : "Ventas del mes"}>
      <Cargando pedido={datos} filas={2}>
        {(d) =>
          d.entregas === 0 ? (
            <EstadoVacio titulo="Aún no hay ventas este mes">Se cuentan cuando registras una entrega.</EstadoVacio>
          ) : (
            <>
              <p className="cifra">{formatearDinero(d.total_valor)}</p>
              <p className="tarjeta__nota">
                {formatearBolsas(d.total_bolsas)} en {d.entregas} {pluralizar(d.entregas, "entrega", "entregas")}
              </p>
            </>
          )
        }
      </Cargando>
    </Card>
  );
}

export default function Home() {
  useTitulo("Inicio");
  const { usuario } = useAuth();
  return (
    <>
      <div className="pagina__cabecera">
        <h1>Hola{usuario ? `, ${usuario}` : ""}</h1>
        <p className="secundario">{formatearFechaLarga(new Date())}</p>
      </div>
      <AvisoDeSaldosNegativos />
      <div className="rejilla">
        <ResumenExistencias />
        <VentasDelMes />
        <PedidosAbiertos />
      </div>
    </>
  );
}
