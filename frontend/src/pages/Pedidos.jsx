
import { useMemo, useState } from "react";

// Datos temporales. Posteriormente vendrán de la API y de la base de datos.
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

const crearDetalleVacio = () => ({
  id: crypto.randomUUID(),
  productoId: "",
  cantidad: "",
  precioUnitario: "",
});

function Pedidos() {
  const [pedidos, setPedidos] = useState([
    {
      id: 1,
      numero: "PED-0001",
      tiendaId: 1,
      fecha: "2026-12-01",
      observaciones: "Entrega en la mañana",
      estado: "Abierto",
      detalles: [
        {
          id: "muestra-1",
          productoId: 1,
          cantidad: 20,
          precioUnitario: 3500,
        },
        {
          id: "muestra-2",
          productoId: 2,
          cantidad: 10,
          precioUnitario: 2800,
        },
      ],
    },
    {
      id: 2,
      numero: "PED-0002",
      tiendaId: 2,
      fecha: "2026-12-02",
      observaciones: "",
      estado: "Abierto",
      detalles: [
        {
          id: "muestra-3",
          productoId: 3,
          cantidad: 15,
          precioUnitario: 2500,
        },
      ],
    },
  ]);

  const [mostrarFormulario, setMostrarFormulario] = useState(false);
  const [pedidoSeleccionado, setPedidoSeleccionado] = useState(null);
  const [busqueda, setBusqueda] = useState("");
  const [filtroEstado, setFiltroEstado] = useState("Todos");

  const [formulario, setFormulario] = useState({
    tiendaId: "",
    fecha: obtenerFechaLocal(),
    observaciones: "",
    detalles: [crearDetalleVacio()],
  });

  const pedidosFiltrados = useMemo(() => {
    return pedidos.filter((pedido) => {
      const tienda = tiendasDisponibles.find(
        (item) => item.id === pedido.tiendaId
      );

      const coincideBusqueda =
        pedido.numero.toLowerCase().includes(busqueda.toLowerCase()) ||
        tienda?.nombre.toLowerCase().includes(busqueda.toLowerCase());

      const coincideEstado =
        filtroEstado === "Todos" || pedido.estado === filtroEstado;

      return coincideBusqueda && coincideEstado;
    });
  }, [pedidos, busqueda, filtroEstado]);

  const calcularTotal = (detalles) =>
    detalles.reduce(
      (total, detalle) =>
        total +
        Number(detalle.cantidad || 0) *
          Number(detalle.precioUnitario || 0),
      0
    );

  const actualizarDetalle = (id, campo, valor) => {
    setFormulario((anterior) => ({
      ...anterior,
      detalles: anterior.detalles.map((detalle) =>
        detalle.id === id ? { ...detalle, [campo]: valor } : detalle
      ),
    }));
  };

  const agregarDetalle = () => {
    setFormulario((anterior) => ({
      ...anterior,
      detalles: [...anterior.detalles, crearDetalleVacio()],
    }));
  };

  const eliminarDetalle = (id) => {
    setFormulario((anterior) => ({
      ...anterior,
      detalles:
        anterior.detalles.length > 1
          ? anterior.detalles.filter((detalle) => detalle.id !== id)
          : anterior.detalles,
    }));
  };

  const reiniciarFormulario = () => {
    setFormulario({
      tiendaId: "",
      fecha: obtenerFechaLocal(),
      observaciones: "",
      detalles: [crearDetalleVacio()],
    });
  };

  const registrarPedido = (e) => {
    e.preventDefault();

    if (!formulario.tiendaId) {
      alert("Selecciona una tienda.");
      return;
    }

    if (!formulario.fecha) {
      alert("Selecciona la fecha del pedido.");
      return;
    }

    const detallesValidos = formulario.detalles.every(
      (detalle) =>
        detalle.productoId !== "" &&
        Number.isInteger(Number(detalle.cantidad)) &&
        Number(detalle.cantidad) > 0 &&
        Number.isFinite(Number(detalle.precioUnitario)) &&
        Number(detalle.precioUnitario) > 0
    );

    if (!detallesValidos) {
      alert(
        "Verifica los productos, las cantidades y los precios. La cantidad debe ser un número entero y el precio debe ser mayor que cero."
      );
      return;
    }

    const productosRepetidos =
      new Set(formulario.detalles.map((detalle) => detalle.productoId)).size !==
      formulario.detalles.length;

    if (productosRepetidos) {
      alert(
        "No agregues el mismo producto dos veces. Modifica la cantidad en su línea correspondiente."
      );
      return;
    }

    const nuevoId =
      pedidos.length > 0
        ? Math.max(...pedidos.map((pedido) => pedido.id)) + 1
        : 1;

    const nuevoPedido = {
      id: nuevoId,
      numero: `PED-${String(nuevoId).padStart(4, "0")}`,
      tiendaId: Number(formulario.tiendaId),
      fecha: formulario.fecha,
      observaciones: formulario.observaciones.trim(),
      estado: "Abierto",
      detalles: formulario.detalles.map((detalle) => ({
        ...detalle,
        productoId: Number(detalle.productoId),
        cantidad: Number(detalle.cantidad),
        precioUnitario: Number(detalle.precioUnitario),
      })),
    };

    setPedidos((anteriores) => [nuevoPedido, ...anteriores]);
    setMostrarFormulario(false);
    reiniciarFormulario();
  };

  const cantidadPedidosAbiertos = pedidos.filter(
    (pedido) => pedido.estado === "Abierto"
  ).length;

  const cantidadPedidosCerrados = pedidos.filter(
    (pedido) => pedido.estado === "Cerrado"
  ).length;

  const obtenerNombreTienda = (tiendaId) =>
    tiendasDisponibles.find((tienda) => tienda.id === tiendaId)?.nombre ||
    "Tienda no encontrada";

  const obtenerNombreProducto = (productoId) =>
    productosDisponibles.find((producto) => producto.id === productoId)
      ?.nombre || "Producto no encontrado";

  return (
    <div className="page-content">
      <div className="page-header">
        <div>
          <h1>Pedidos</h1>
          <p>Registra y consulta los pedidos realizados por las tiendas.</p>
        </div>

        <button
          className="primary-button"
          onClick={() => setMostrarFormulario(true)}
        >
          + Registrar pedido
        </button>
      </div>

      <div className="dashboard-cards">
        <div className="stat-card">
          <span>Total de pedidos</span>
          <h2>{pedidos.length}</h2>
        </div>

        <div className="stat-card">
          <span>Pedidos abiertos</span>
          <h2>{cantidadPedidosAbiertos}</h2>
        </div>

        <div className="stat-card">
          <span>Pedidos cerrados</span>
          <h2>{cantidadPedidosCerrados}</h2>
        </div>
      </div>

      <div className="products-toolbar">
        <input
          className="products-search"
          type="text"
          placeholder="Buscar por número o tienda..."
          value={busqueda}
          onChange={(e) => setBusqueda(e.target.value)}
        />

        <select
          value={filtroEstado}
          onChange={(e) => setFiltroEstado(e.target.value)}
        >
          <option value="Todos">Todos los estados</option>
          <option value="Abierto">Abiertos</option>
          <option value="Cerrado">Cerrados</option>
        </select>
      </div>

      <div className="table-container">
        <table className="data-table">
          <thead>
            <tr>
              <th>Número</th>
              <th>Fecha</th>
              <th>Tienda</th>
              <th>Productos</th>
              <th>Total</th>
              <th>Estado</th>
              <th>Acciones</th>
            </tr>
          </thead>

          <tbody>
            {pedidosFiltrados.length > 0 ? (
              pedidosFiltrados.map((pedido) => (
                <tr key={pedido.id}>
                  <td>{pedido.numero}</td>
                  <td>{pedido.fecha}</td>
                  <td>{obtenerNombreTienda(pedido.tiendaId)}</td>
                  <td>{pedido.detalles.length}</td>
                  <td>{formatoCOP.format(calcularTotal(pedido.detalles))}</td>
                  <td>
                    <span
                      className={
                        pedido.estado === "Abierto"
                          ? "status-active"
                          : "status-inactive"
                      }
                    >
                      {pedido.estado}
                    </span>
                  </td>
                  <td>
                    <button
                      className="edit-button"
                      onClick={() => setPedidoSeleccionado(pedido)}
                    >
                      Ver detalle
                    </button>
                  </td>
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan="7" className="empty-message">
                  No se encontraron pedidos.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {mostrarFormulario && (
        <div className="modal-overlay">
          <div className="product-modal order-modal">
            <div className="modal-header">
              <div>
                <h2>Registrar pedido</h2>
                <p>Completa la información y agrega los productos solicitados.</p>
              </div>
              <button
                className="close-button"
                onClick={() => {
                  setMostrarFormulario(false);
                  reiniciarFormulario();
                }}
              >
                ×
              </button>
            </div>

            <form onSubmit={registrarPedido}>
              <div className="form-group">
                <label>Tienda *</label>
                <select
                  value={formulario.tiendaId}
                  onChange={(e) =>
                    setFormulario({
                      ...formulario,
                      tiendaId: e.target.value,
                    })
                  }
                  required
                >
                  <option value="">Selecciona una tienda</option>
                  {tiendasDisponibles.map((tienda) => (
                    <option key={tienda.id} value={tienda.id}>
                      {tienda.nombre}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label>Fecha del pedido *</label>
                <input
                  type="date"
                  value={formulario.fecha}
                  onChange={(e) =>
                    setFormulario({
                      ...formulario,
                      fecha: e.target.value,
                    })
                  }
                  required
                />
              </div>

              <div className="order-details-header">
                <h3>Productos solicitados</h3>
                <button
                  type="button"
                  className="secondary-button"
                  onClick={agregarDetalle}
                >
                  + Agregar producto
                </button>
              </div>

              {formulario.detalles.map((detalle, index) => (
                <div className="order-line" key={detalle.id}>
                  <div className="form-group">
                    <label>Producto {index + 1} *</label>
                    <select
                      value={detalle.productoId}
                      onChange={(e) =>
                        actualizarDetalle(
                          detalle.id,
                          "productoId",
                          e.target.value
                        )
                      }
                      required
                    >
                      <option value="">Selecciona un producto</option>
                      {productosDisponibles.map((producto) => (
                        <option
                          key={producto.id}
                          value={producto.id}
                          disabled={formulario.detalles.some(
                            (otro) =>
                              otro.id !== detalle.id &&
                              String(otro.productoId) === String(producto.id)
                          )}
                        >
                          {producto.nombre}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="form-group">
                    <label>Cantidad (bolsas) *</label>
                    <input
                      type="number"
                      min="1"
                      step="1"
                      value={detalle.cantidad}
                      onChange={(e) =>
                        actualizarDetalle(
                          detalle.id,
                          "cantidad",
                          e.target.value
                        )
                      }
                      placeholder="Ej. 20"
                      required
                    />
                  </div>

                  <div className="form-group">
                    <label>Precio por bolsa (COP) *</label>
                    <input
                      type="number"
                      min="1"
                      step="1"
                      value={detalle.precioUnitario}
                      onChange={(e) =>
                        actualizarDetalle(
                          detalle.id,
                          "precioUnitario",
                          e.target.value
                        )
                      }
                      placeholder="Ej. 3500"
                      required
                    />
                  </div>

                  <div className="order-line-total">
                    <span>Subtotal</span>
                    <strong>
                      {formatoCOP.format(
                        Number(detalle.cantidad || 0) *
                          Number(detalle.precioUnitario || 0)
                      )}
                    </strong>
                  </div>

                  {formulario.detalles.length > 1 && (
                    <button
                      type="button"
                      className="remove-line-button"
                      onClick={() => eliminarDetalle(detalle.id)}
                      title="Eliminar producto"
                    >
                      ×
                    </button>
                  )}
                </div>
              ))}

              <div className="form-group">
                <label>Observaciones</label>
                <textarea
                  rows="3"
                  value={formulario.observaciones}
                  onChange={(e) =>
                    setFormulario({
                      ...formulario,
                      observaciones: e.target.value,
                    })
                  }
                  placeholder="Indicaciones adicionales para el pedido..."
                />
              </div>

              <div className="order-grand-total">
                <span>Total del pedido</span>
                <strong>
                  {formatoCOP.format(calcularTotal(formulario.detalles))}
                </strong>
              </div>

              <div className="modal-actions">
                <button
                  type="button"
                  className="cancel-button"
                  onClick={() => {
                    setMostrarFormulario(false);
                    reiniciarFormulario();
                  }}
                >
                  Cancelar
                </button>
                <button type="submit" className="primary-button">
                  Registrar pedido
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {pedidoSeleccionado && (
        <div className="modal-overlay">
          <div className="product-modal order-modal">
            <div className="modal-header">
              <div>
                <h2>Detalle del pedido</h2>
                <p>{pedidoSeleccionado.numero}</p>
              </div>
              <button
                className="close-button"
                onClick={() => setPedidoSeleccionado(null)}
              >
                ×
              </button>
            </div>

            <div className="order-summary">
              <p>
                <strong>Tienda:</strong>{" "}
                {obtenerNombreTienda(pedidoSeleccionado.tiendaId)}
              </p>
              <p>
                <strong>Fecha:</strong> {pedidoSeleccionado.fecha}
              </p>
              <p>
                <strong>Estado:</strong> {pedidoSeleccionado.estado}
              </p>
              {pedidoSeleccionado.observaciones && (
                <p>
                  <strong>Observaciones:</strong>{" "}
                  {pedidoSeleccionado.observaciones}
                </p>
              )}
            </div>

            <div className="table-container">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Producto</th>
                    <th>Cantidad</th>
                    <th>Precio por bolsa</th>
                    <th>Subtotal</th>
                  </tr>
                </thead>
                <tbody>
                  {pedidoSeleccionado.detalles.map((detalle) => (
                    <tr key={detalle.id}>
                      <td>{obtenerNombreProducto(detalle.productoId)}</td>
                      <td>{detalle.cantidad} bolsas</td>
                      <td>{formatoCOP.format(detalle.precioUnitario)}</td>
                      <td>
                        {formatoCOP.format(
                          detalle.cantidad * detalle.precioUnitario
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="order-grand-total">
              <span>Total del pedido</span>
              <strong>
                {formatoCOP.format(
                  calcularTotal(pedidoSeleccionado.detalles)
                )}
              </strong>
            </div>

            <div className="modal-actions">
              <button
                className="cancel-button"
                onClick={() => setPedidoSeleccionado(null)}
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

export default Pedidos;
