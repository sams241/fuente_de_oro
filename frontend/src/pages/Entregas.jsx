
import { useMemo, useState } from "react";

const tiendasDisponibles = [
  { id: 1, nombre: "Tienda La Esperanza" },
  { id: 2, nombre: "Minimercado El Progreso" },
  { id: 3, nombre: "Comercializadora San José" },
];

const productosDisponibles = [
  { id: 1, nombre: "Plátano hartón" },
  { id: 2, nombre: "Plátano dominico" },
  { id: 3, nombre: "Plátano guayabo" },
];

const pedidosIniciales = [
  {
    id: 1,
    numero: "PED-0001",
    tiendaId: 1,
    fecha: "2026-12-01",
    detalles: [
      { productoId: 1, cantidad: 20, precioUnitario: 3500 },
      { productoId: 2, cantidad: 10, precioUnitario: 2800 },
    ],
  },
  {
    id: 2,
    numero: "PED-0002",
    tiendaId: 2,
    fecha: "2026-12-02",
    detalles: [
      { productoId: 3, cantidad: 15, precioUnitario: 2500 },
    ],
  },
];

const formatoCOP = new Intl.NumberFormat("es-CO", {
  style: "currency",
  currency: "COP",
  maximumFractionDigits: 0,
});

const obtenerFechaLocal = () => {
  const fecha = new Date();
  const anio = fecha.getFullYear();
  const mes = String(fecha.getMonth() + 1).padStart(2, "0");
  const dia = String(fecha.getDate()).padStart(2, "0");

  return `${anio}-${mes}-${dia}`;
};

function Entregas() {
  const [pedidos] = useState(pedidosIniciales);

  const [entregas, setEntregas] = useState([
    {
      id: 1,
      numero: "ENT-0001",
      pedidoId: 1,
      fecha: "2026-12-02",
      observaciones: "Entrega completa de ejemplo",
      detalles: [
        { productoId: 1, cantidad: 20 },
        { productoId: 2, cantidad: 10 },
      ],
    },
  ]);

  const [mostrarFormulario, setMostrarFormulario] = useState(false);
  const [entregaSeleccionada, setEntregaSeleccionada] = useState(null);

  const [pedidoIdSeleccionado, setPedidoIdSeleccionado] = useState("");
  const [fecha, setFecha] = useState(obtenerFechaLocal());
  const [observaciones, setObservaciones] = useState("");
  const [busqueda, setBusqueda] = useState("");

  // Obtener nombres de productos, tiendas y pedidos.

  const obtenerNombreProducto = (productoId) =>
    productosDisponibles.find(
      (producto) => producto.id === productoId
    )?.nombre || "Producto no encontrado";

  const obtenerNombreTienda = (tiendaId) =>
    tiendasDisponibles.find(
      (tienda) => tienda.id === tiendaId
    )?.nombre || "Tienda no encontrada";

  const obtenerPedido = (pedidoId) =>
    pedidos.find((pedido) => pedido.id === Number(pedidoId));

  // Calcular las bolsas entregadas de un producto en un pedido.

  const obtenerCantidadEntregada = (pedidoId, productoId) => {
    return entregas.reduce((total, entrega) => {
      if (entrega.pedidoId !== pedidoId) return total;

      const detalle = entrega.detalles.find(
        (item) => item.productoId === productoId
      );

      return total + (detalle ? detalle.cantidad : 0);
    }, 0);
  };

  // Calcular las cantidades pendientes.

  const obtenerPendiente = (pedido, productoId) => {
    const detalle = pedido.detalles.find(
      (item) => item.productoId === productoId
    );

    if (!detalle) return 0;

    return (
      detalle.cantidad -
      obtenerCantidadEntregada(pedido.id, productoId)
    );
  };

  // Determinar el estado de cada pedido.

  const pedidosConEstado = useMemo(() => {
    return pedidos.map((pedido) => {
      const pendienteTotal = pedido.detalles.reduce(
        (total, detalle) =>
          total + obtenerPendiente(pedido, detalle.productoId),
        0
      );

      return {
        ...pedido,
        pendienteTotal,
        estado: pendienteTotal === 0 ? "Entregado" : "Abierto",
      };
    });
  }, [pedidos, entregas]);

  const pedidosAbiertos = pedidosConEstado.filter(
    (pedido) => pedido.estado === "Abierto"
  );

  const pedidoSeleccionado = obtenerPedido(pedidoIdSeleccionado);

  // Filtrar historial de entregas.

  const entregasFiltradas = entregas.filter((entrega) => {
    const pedido = obtenerPedido(entrega.pedidoId);

    const tienda = pedido
      ? obtenerNombreTienda(pedido.tiendaId)
      : "";

    return (
      entrega.numero.toLowerCase().includes(busqueda.toLowerCase()) ||
      (pedido?.numero || "")
        .toLowerCase()
        .includes(busqueda.toLowerCase()) ||
      tienda.toLowerCase().includes(busqueda.toLowerCase())
    );
  });

  // Estadísticas.

  const totalBolsasEntregadas = entregas.reduce(
    (total, entrega) =>
      total +
      entrega.detalles.reduce(
        (subtotal, detalle) => subtotal + detalle.cantidad,
        0
      ),
    0
  );

  const pedidosEntregados = pedidosConEstado.filter(
    (pedido) => pedido.estado === "Entregado"
  ).length;

  // Abrir y cerrar formulario.

  const abrirFormulario = () => {
    setPedidoIdSeleccionado("");
    setFecha(obtenerFechaLocal());
    setObservaciones("");
    setMostrarFormulario(true);
  };

  const cerrarFormulario = () => {
    setMostrarFormulario(false);
    setPedidoIdSeleccionado("");
  };

  // Registrar entrega completa.

  const registrarEntrega = (e) => {
    e.preventDefault();

    if (!pedidoSeleccionado) {
      alert("Selecciona un pedido abierto.");
      return;
    }

    if (!fecha) {
      alert("Selecciona la fecha de entrega.");
      return;
    }

    // Todas las cantidades solicitadas se entregan en una operación.
    const detallesEntrega = pedidoSeleccionado.detalles.map(
      (detalle) => ({
        productoId: detalle.productoId,
        cantidad: obtenerPendiente(
          pedidoSeleccionado,
          detalle.productoId
        ),
      })
    );

    // Verificar que el pedido todavía tenga cantidades pendientes.
    if (
      detallesEntrega.some(
        (detalle) =>
          !Number.isInteger(detalle.cantidad) ||
          detalle.cantidad <= 0
      )
    ) {
      alert(
        "Este pedido no tiene cantidades pendientes para entregar."
      );
      return;
    }

    const nuevoId =
      entregas.length > 0
        ? Math.max(...entregas.map((entrega) => entrega.id)) + 1
        : 1;

    const nuevaEntrega = {
      id: nuevoId,
      numero: `ENT-${String(nuevoId).padStart(4, "0")}`,
      pedidoId: pedidoSeleccionado.id,
      fecha,
      observaciones: observaciones.trim(),
      detalles: detallesEntrega,
    };

    setEntregas((anteriores) => [
      nuevaEntrega,
      ...anteriores,
    ]);

    cerrarFormulario();

    alert("La entrega completa se registró correctamente.");
  };

  return (
    <div className="page-content">

      {/* Encabezado */}

      <div className="page-header">
        <div>
          <h1>Entregas</h1>
          <p>
            Registra y consulta las entregas completas de los pedidos.
          </p>
        </div>

        <button
          className="primary-button"
          onClick={abrirFormulario}
          disabled={pedidosAbiertos.length === 0}
        >
          + Registrar entrega
        </button>
      </div>

      {/* Estadísticas */}

      <div className="dashboard-cards">
        <div className="stat-card">
          <span>Total de entregas</span>
          <h2>{entregas.length}</h2>
        </div>

        <div className="stat-card">
          <span>Bolsas entregadas</span>
          <h2>{totalBolsasEntregadas}</h2>
        </div>

        <div className="stat-card">
          <span>Pedidos abiertos</span>
          <h2>{pedidosAbiertos.length}</h2>
        </div>

        <div className="stat-card">
          <span>Pedidos entregados</span>
          <h2>{pedidosEntregados}</h2>
        </div>
      </div>

      {/* Búsqueda */}

      <div className="products-toolbar">
        <input
          className="products-search"
          type="text"
          placeholder="Buscar por entrega, pedido o tienda..."
          value={busqueda}
          onChange={(e) => setBusqueda(e.target.value)}
        />
      </div>

      {/* Historial de entregas */}

      <div className="table-container">
        <table className="data-table">
          <thead>
            <tr>
              <th>Número de entrega</th>
              <th>Pedido</th>
              <th>Tienda</th>
              <th>Fecha</th>
              <th>Productos</th>
              <th>Bolsas entregadas</th>
              <th>Acciones</th>
            </tr>
          </thead>

          <tbody>
            {entregasFiltradas.length > 0 ? (
              entregasFiltradas.map((entrega) => {
                const pedido = obtenerPedido(entrega.pedidoId);

                const cantidadTotal = entrega.detalles.reduce(
                  (total, detalle) =>
                    total + detalle.cantidad,
                  0
                );

                return (
                  <tr key={entrega.id}>
                    <td>{entrega.numero}</td>

                    <td>
                      {pedido?.numero || "No encontrado"}
                    </td>

                    <td>
                      {pedido
                        ? obtenerNombreTienda(pedido.tiendaId)
                        : "No encontrada"}
                    </td>

                    <td>{entrega.fecha}</td>

                    <td>{entrega.detalles.length}</td>

                    <td>{cantidadTotal}</td>

                    <td>
                      <button
                        className="edit-button"
                        onClick={() =>
                          setEntregaSeleccionada(entrega)
                        }
                      >
                        Ver detalle
                      </button>
                    </td>
                  </tr>
                );
              })
            ) : (
              <tr>
                <td colSpan="7" className="empty-message">
                  No se encontraron entregas.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Formulario de entrega completa */}

      {mostrarFormulario && (
        <div className="modal-overlay">
          <div className="product-modal delivery-modal">

            <div className="modal-header">
              <div>
                <h2>Registrar entrega completa</h2>
                <p>
                  Selecciona el pedido que será entregado en su totalidad.
                </p>
              </div>

              <button
                className="close-button"
                onClick={cerrarFormulario}
              >
                ×
              </button>
            </div>

            <form onSubmit={registrarEntrega}>

              <div className="form-group">
                <label>Pedido abierto *</label>

                <select
                  value={pedidoIdSeleccionado}
                  onChange={(e) =>
                    setPedidoIdSeleccionado(e.target.value)
                  }
                  required
                >
                  <option value="">
                    Selecciona un pedido
                  </option>

                  {pedidosAbiertos.map((pedido) => (
                    <option
                      key={pedido.id}
                      value={pedido.id}
                    >
                      {pedido.numero} -{" "}
                      {obtenerNombreTienda(pedido.tiendaId)}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label>Fecha de entrega *</label>

                <input
                  type="date"
                  value={fecha}
                  onChange={(e) => setFecha(e.target.value)}
                  required
                />
              </div>

              {/* Productos del pedido */}

              {pedidoSeleccionado && (
                <>
                  <div className="delivery-info">
                    <strong>Productos del pedido</strong>

                    <p>
                      Tienda:{" "}
                      {obtenerNombreTienda(
                        pedidoSeleccionado.tiendaId
                      )}
                    </p>

                    <p>
                      Se entregarán todas las bolsas solicitadas
                      en una sola operación.
                    </p>
                  </div>

                  <div className="table-container">
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Producto</th>
                          <th>Cantidad solicitada</th>
                          <th>Cantidad a entregar</th>
                        </tr>
                      </thead>

                      <tbody>
                        {pedidoSeleccionado.detalles.map(
                          (detalle) => (
                            <tr key={detalle.productoId}>
                              <td>
                                {obtenerNombreProducto(
                                  detalle.productoId
                                )}
                              </td>

                              <td>
                                {detalle.cantidad} bolsas
                              </td>

                              <td>
                                <strong>
                                  {detalle.cantidad} bolsas
                                </strong>
                              </td>
                            </tr>
                          )
                        )}
                      </tbody>
                    </table>
                  </div>

                  <div className="delivery-info">
                    <strong>
                      Total de bolsas a entregar:{" "}
                      {pedidoSeleccionado.detalles.reduce(
                        (total, detalle) =>
                          total + detalle.cantidad,
                        0
                      )}
                    </strong>
                  </div>
                </>
              )}

              <div className="form-group">
                <label>Observaciones</label>

                <textarea
                  rows="3"
                  value={observaciones}
                  onChange={(e) =>
                    setObservaciones(e.target.value)
                  }
                  placeholder="Observaciones de la entrega..."
                />
              </div>

              <div className="modal-actions">
                <button
                  type="button"
                  className="cancel-button"
                  onClick={cerrarFormulario}
                >
                  Cancelar
                </button>

                <button
                  type="submit"
                  className="primary-button"
                  disabled={!pedidoSeleccionado}
                >
                  Confirmar entrega completa
                </button>
              </div>

            </form>
          </div>
        </div>
      )}

      {/* Detalle de una entrega */}

      {entregaSeleccionada && (
        <div className="modal-overlay">
          <div className="product-modal delivery-modal">

            <div className="modal-header">
              <div>
                <h2>Detalle de entrega</h2>
                <p>{entregaSeleccionada.numero}</p>
              </div>

              <button
                className="close-button"
                onClick={() => setEntregaSeleccionada(null)}
              >
                ×
              </button>
            </div>

            <div className="order-summary">
              <p>
                <strong>Pedido:</strong>{" "}
                {obtenerPedido(
                  entregaSeleccionada.pedidoId
                )?.numero}
              </p>

              <p>
                <strong>Tienda:</strong>{" "}
                {obtenerNombreTienda(
                  obtenerPedido(
                    entregaSeleccionada.pedidoId
                  )?.tiendaId
                )}
              </p>

              <p>
                <strong>Fecha:</strong>{" "}
                {entregaSeleccionada.fecha}
              </p>

              {entregaSeleccionada.observaciones && (
                <p>
                  <strong>Observaciones:</strong>{" "}
                  {entregaSeleccionada.observaciones}
                </p>
              )}
            </div>

            <div className="table-container">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Producto</th>
                    <th>Cantidad entregada</th>
                  </tr>
                </thead>

                <tbody>
                  {entregaSeleccionada.detalles.map(
                    (detalle) => (
                      <tr key={detalle.productoId}>
                        <td>
                          {obtenerNombreProducto(
                            detalle.productoId
                          )}
                        </td>

                        <td>
                          {detalle.cantidad} bolsas
                        </td>
                      </tr>
                    )
                  )}
                </tbody>
              </table>
            </div>

            <div className="modal-actions">
              <button
                className="cancel-button"
                onClick={() => setEntregaSeleccionada(null)}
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

export default Entregas;
