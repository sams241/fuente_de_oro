
import { useMemo, useState } from "react";

const movimientosIniciales = [
  {
    id: 1,
    numero: "MOV-0001",
    fecha: "2026-12-01",
    tipo: "Entrada",
    producto: "Plátano hartón",
    codigoProducto: "PLA-001",
    cantidad: 50,
    origen: "Compra",
    documento: "COM-0001",
    observaciones: "Ingreso por compra a proveedor.",
  },
  {
    id: 2,
    numero: "MOV-0002",
    fecha: "2026-12-01",
    tipo: "Entrada",
    producto: "Plátano dominico",
    codigoProducto: "PLA-002",
    cantidad: 30,
    origen: "Compra",
    documento: "COM-0001",
    observaciones: "Ingreso por compra a proveedor.",
  },
  {
    id: 3,
    numero: "MOV-0003",
    fecha: "2026-12-02",
    tipo: "Salida",
    producto: "Plátano hartón",
    codigoProducto: "PLA-001",
    cantidad: 20,
    origen: "Entrega",
    documento: "ENT-0001",
    observaciones: "Salida correspondiente a un pedido entregado.",
  },
  {
    id: 4,
    numero: "MOV-0004",
    fecha: "2026-12-02",
    tipo: "Salida",
    producto: "Plátano dominico",
    codigoProducto: "PLA-002",
    cantidad: 10,
    origen: "Entrega",
    documento: "ENT-0001",
    observaciones: "Salida correspondiente a un pedido entregado.",
  },
  {
    id: 5,
    numero: "MOV-0005",
    fecha: "2026-12-03",
    tipo: "Entrada",
    producto: "Plátano guayabo",
    codigoProducto: "PLA-003",
    cantidad: 25,
    origen: "Compra",
    documento: "COM-0002",
    observaciones: "Ingreso por compra a proveedor.",
  },
  {
    id: 6,
    numero: "MOV-0006",
    fecha: "2026-12-03",
    tipo: "Salida",
    producto: "Plátano guayabo",
    codigoProducto: "PLA-003",
    cantidad: 15,
    origen: "Entrega",
    documento: "ENT-0002",
    observaciones: "Salida correspondiente a un pedido entregado.",
  },
];

function formatearFecha(fecha) {
  if (!fecha) return "—";

  return new Date(`${fecha}T00:00:00`).toLocaleDateString("es-CO", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

function Movimientos() {
  const [movimientos] = useState(movimientosIniciales);
  const [busqueda, setBusqueda] = useState("");
  const [filtroTipo, setFiltroTipo] = useState("Todos");
  const [filtroOrigen, setFiltroOrigen] = useState("Todos");
  const [fechaDesde, setFechaDesde] = useState("");
  const [fechaHasta, setFechaHasta] = useState("");
  const [movimientoSeleccionado, setMovimientoSeleccionado] =
    useState(null);

  const movimientosFiltrados = useMemo(() => {
    return movimientos.filter((movimiento) => {
      const texto = busqueda.toLowerCase();

      const coincideBusqueda =
        movimiento.numero.toLowerCase().includes(texto) ||
        movimiento.producto.toLowerCase().includes(texto) ||
        movimiento.codigoProducto.toLowerCase().includes(texto) ||
        movimiento.documento.toLowerCase().includes(texto);

      const coincideTipo =
        filtroTipo === "Todos" || movimiento.tipo === filtroTipo;

      const coincideOrigen =
        filtroOrigen === "Todos" || movimiento.origen === filtroOrigen;

      const coincideFechaDesde =
        !fechaDesde || movimiento.fecha >= fechaDesde;

      const coincideFechaHasta =
        !fechaHasta || movimiento.fecha <= fechaHasta;

      return (
        coincideBusqueda &&
        coincideTipo &&
        coincideOrigen &&
        coincideFechaDesde &&
        coincideFechaHasta
      );
    });
  }, [
    movimientos,
    busqueda,
    filtroTipo,
    filtroOrigen,
    fechaDesde,
    fechaHasta,
  ]);

  const totalEntradas = movimientos.reduce(
    (total, movimiento) =>
      movimiento.tipo === "Entrada" ? total + movimiento.cantidad : total,
    0
  );

  const totalSalidas = movimientos.reduce(
    (total, movimiento) =>
      movimiento.tipo === "Salida" ? total + movimiento.cantidad : total,
    0
  );

  const balanceNeto = totalEntradas - totalSalidas;

  const limpiarFiltros = () => {
    setBusqueda("");
    setFiltroTipo("Todos");
    setFiltroOrigen("Todos");
    setFechaDesde("");
    setFechaHasta("");
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1>Movimientos de inventario</h1>
          <p>
            Consulta el historial de entradas y salidas de productos de la
            bodega.
          </p>
        </div>
      </div>

      {/* Tarjetas de resumen */}
      <div className="movement-stats">
        <div className="movement-stat-card">
          <div className="movement-stat-icon total-icon">↔</div>
          <div>
            <span>Total de movimientos</span>
            <h2>{movimientos.length}</h2>
          </div>
        </div>

        <div className="movement-stat-card">
          <div className="movement-stat-icon entry-icon">↓</div>
          <div>
            <span>Total de entradas</span>
            <h2>{totalEntradas} bolsas</h2>
          </div>
        </div>

        <div className="movement-stat-card">
          <div className="movement-stat-icon exit-icon">↑</div>
          <div>
            <span>Total de salidas</span>
            <h2>{totalSalidas} bolsas</h2>
          </div>
        </div>

        <div className="movement-stat-card">
          <div className="movement-stat-icon balance-icon">=</div>
          <div>
            <span>Balance neto</span>
            <h2>{balanceNeto} bolsas</h2>
          </div>
        </div>
      </div>

      {/* Filtros */}
      <section className="content-card">
        <div className="section-heading">
          <div>
            <h2>Historial de movimientos</h2>
            <p>
              Registros generados por las operaciones del sistema.
            </p>
          </div>
          <span className="movement-count">
            {movimientosFiltrados.length} registros
          </span>
        </div>

        <div className="movement-filters">
          <div className="filter-search">
            <label htmlFor="movement-search">Buscar</label>
            <input
              id="movement-search"
              type="text"
              placeholder="Número, producto o documento..."
              value={busqueda}
              onChange={(e) => setBusqueda(e.target.value)}
            />
          </div>

          <div className="filter-field">
            <label htmlFor="movement-type">Tipo de movimiento</label>
            <select
              id="movement-type"
              value={filtroTipo}
              onChange={(e) => setFiltroTipo(e.target.value)}
            >
              <option value="Todos">Todos</option>
              <option value="Entrada">Entrada</option>
              <option value="Salida">Salida</option>
            </select>
          </div>

          <div className="filter-field">
            <label htmlFor="movement-origin">Origen</label>
            <select
              id="movement-origin"
              value={filtroOrigen}
              onChange={(e) => setFiltroOrigen(e.target.value)}
            >
              <option value="Todos">Todos</option>
              <option value="Compra">Compra</option>
              <option value="Entrega">Entrega</option>
              <option value="Traslado">Traslado</option>
            </select>
          </div>

          <div className="filter-field">
            <label htmlFor="movement-from">Desde</label>
            <input
              id="movement-from"
              type="date"
              value={fechaDesde}
              onChange={(e) => setFechaDesde(e.target.value)}
            />
          </div>

          <div className="filter-field">
            <label htmlFor="movement-to">Hasta</label>
            <input
              id="movement-to"
              type="date"
              value={fechaHasta}
              onChange={(e) => setFechaHasta(e.target.value)}
            />
          </div>

          <button
            type="button"
            className="secondary-button movement-clear-button"
            onClick={limpiarFiltros}
          >
            Limpiar filtros
          </button>
        </div>

        {/* Tabla */}
        <div className="table-container">
          <table className="data-table movement-table">
            <thead>
              <tr>
                <th>Número</th>
                <th>Fecha</th>
                <th>Producto</th>
                <th>Tipo</th>
                <th>Cantidad</th>
                <th>Origen</th>
                <th>Documento</th>
                <th>Acciones</th>
              </tr>
            </thead>

            <tbody>
              {movimientosFiltrados.length > 0 ? (
                movimientosFiltrados.map((movimiento) => (
                  <tr key={movimiento.id}>
                    <td className="movement-number">
                      {movimiento.numero}
                    </td>
                    <td>{formatearFecha(movimiento.fecha)}</td>
                    <td>
                      <strong>{movimiento.producto}</strong>
                      <small className="table-subtitle">
                        {movimiento.codigoProducto}
                      </small>
                    </td>
                    <td>
                      <span
                        className={`movement-badge ${
                          movimiento.tipo === "Entrada"
                            ? "movement-entry"
                            : "movement-exit"
                        }`}
                      >
                        {movimiento.tipo}
                      </span>
                    </td>
                    <td>
                      <strong
                        className={
                          movimiento.tipo === "Entrada"
                            ? "quantity-entry"
                            : "quantity-exit"
                        }
                      >
                        {movimiento.tipo === "Entrada" ? "+" : "−"}
                        {movimiento.cantidad} bolsas
                      </strong>
                    </td>
                    <td>{movimiento.origen}</td>
                    <td>{movimiento.documento}</td>
                    <td>
                      <button
                        type="button"
                        className="table-action-button"
                        onClick={() =>
                          setMovimientoSeleccionado(movimiento)
                        }
                      >
                        Ver detalle
                      </button>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="8" className="empty-table">
                    No se encontraron movimientos con esos filtros.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      {/* Modal de detalle */}
      {movimientoSeleccionado && (
        <div
          className="modal-overlay"
          onClick={() => setMovimientoSeleccionado(null)}
        >
          <div
            className="modal-content movement-detail-modal"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal-header">
              <div>
                <h2>Detalle del movimiento</h2>
                <p>{movimientoSeleccionado.numero}</p>
              </div>
              <button
                type="button"
                className="modal-close"
                onClick={() => setMovimientoSeleccionado(null)}
              >
                ×
              </button>
            </div>

            <div className="movement-detail-grid">
              <div>
                <span>Fecha</span>
                <strong>
                  {formatearFecha(movimientoSeleccionado.fecha)}
                </strong>
              </div>

              <div>
                <span>Tipo</span>
                <strong>{movimientoSeleccionado.tipo}</strong>
              </div>

              <div>
                <span>Producto</span>
                <strong>{movimientoSeleccionado.producto}</strong>
              </div>

              <div>
                <span>Código</span>
                <strong>{movimientoSeleccionado.codigoProducto}</strong>
              </div>

              <div>
                <span>Cantidad</span>
                <strong>
                  {movimientoSeleccionado.cantidad} bolsas
                </strong>
              </div>

              <div>
                <span>Origen</span>
                <strong>{movimientoSeleccionado.origen}</strong>
              </div>

              <div>
                <span>Documento relacionado</span>
                <strong>{movimientoSeleccionado.documento}</strong>
              </div>

              <div>
                <span>Observaciones</span>
                <strong>
                  {movimientoSeleccionado.observaciones || "Sin observaciones"}
                </strong>
              </div>
            </div>

            <div className="modal-actions">
              <button
                type="button"
                className="primary-button"
                onClick={() => setMovimientoSeleccionado(null)}
              >
                Cerrar
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default Movimientos;
