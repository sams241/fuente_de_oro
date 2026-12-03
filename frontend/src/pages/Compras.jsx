import { useState } from "react";

const formatoCOP = new Intl.NumberFormat("es-CO", {
  style: "currency",
  currency: "COP",
  maximumFractionDigits: 0,
});

const obtenerFechaActual = () => {
  const fecha = new Date();
  const anio = fecha.getFullYear();
  const mes = String(fecha.getMonth() + 1).padStart(2, "0");
  const dia = String(fecha.getDate()).padStart(2, "0");

  return `${anio}-${mes}-${dia}`;
};

// Datos temporales de ejemplo.
// Posteriormente se consultarán desde la base de datos.
const proveedoresIniciales = [
  {
    id: 1,
    nombre: "Distribuidora Llanera S.A.S.",
    identificacion: "900123456",
    activo: true,
  },
  {
    id: 2,
    nombre: "Carlos Rodríguez",
    identificacion: "1023456789",
    activo: true,
  },
];

const productosIniciales = [
  { id: 1, nombre: "Plátano hartón", activo: true },
  { id: 2, nombre: "Plátano dominico", activo: true },
  { id: 3, nombre: "Plátano guayabo", activo: true },
];

function Compras() {
  const [compras, setCompras] = useState([]);
  const [busqueda, setBusqueda] = useState("");
  const [mostrarFormulario, setMostrarFormulario] = useState(false);
  const [compraSeleccionada, setCompraSeleccionada] = useState(null);
  const [error, setError] = useState("");

  const [proveedorId, setProveedorId] = useState("");
  const [fecha, setFecha] = useState(obtenerFechaActual());
  const [observaciones, setObservaciones] = useState("");

  const [detalles, setDetalles] = useState([
    { productoId: "", cantidad: "", precio: "" },
  ]);

  const proveedoresActivos = proveedoresIniciales.filter(
    (proveedor) => proveedor.activo
  );

  const productosActivos = productosIniciales.filter(
    (producto) => producto.activo
  );

  const agregarDetalle = () => {
    setDetalles([
      ...detalles,
      { productoId: "", cantidad: "", precio: "" },
    ]);
  };

  const actualizarDetalle = (index, campo, valor) => {
    const nuevosDetalles = [...detalles];
    nuevosDetalles[index][campo] = valor;
    setDetalles(nuevosDetalles);
  };

  const eliminarDetalle = (index) => {
    if (detalles.length === 1) {
      setError("Una compra debe tener al menos un producto.");
      return;
    }

    setDetalles(detalles.filter((_, i) => i !== index));
    setError("");
  };

  const calcularSubtotal = (detalle) => {
    return Number(detalle.cantidad) * Number(detalle.precio);
  };

  const totalCompra = detalles.reduce(
    (total, detalle) => total + calcularSubtotal(detalle),
    0
  );

  const limpiarFormulario = () => {
    setProveedorId("");
    setFecha(obtenerFechaActual());
    setObservaciones("");
    setDetalles([{ productoId: "", cantidad: "", precio: "" }]);
    setError("");
  };

  const registrarCompra = (e) => {
    e.preventDefault();
    setError("");

    if (!proveedorId) {
      setError("Selecciona un proveedor.");
      return;
    }

    if (!fecha) {
      setError("Selecciona la fecha de la compra.");
      return;
    }

    if (detalles.length === 0) {
      setError("Agrega al menos un producto.");
      return;
    }

    for (const detalle of detalles) {
      if (!detalle.productoId) {
        setError("Selecciona un producto en cada detalle.");
        return;
      }

      if (
        !Number.isInteger(Number(detalle.cantidad)) ||
        Number(detalle.cantidad) <= 0
      ) {
        setError("Las cantidades deben ser números enteros mayores que cero.");
        return;
      }

      if (
        detalle.precio === "" ||
        !Number.isFinite(Number(detalle.precio)) ||
        Number(detalle.precio) <= 0
      ) {
        setError("El precio por bolsa debe ser mayor que cero.");
        return;
      }
    }

    const productosSeleccionados = detalles.map(
      (detalle) => detalle.productoId
    );

    if (new Set(productosSeleccionados).size !== productosSeleccionados.length) {
      setError(
        "No puedes repetir un producto. Modifica la cantidad en su misma fila."
      );
      return;
    }

    const proveedor = proveedoresActivos.find(
      (item) => item.id === Number(proveedorId)
    );

    const detallesCompra = detalles.map((detalle) => {
      const producto = productosActivos.find(
        (item) => item.id === Number(detalle.productoId)
      );

      const cantidad = Number(detalle.cantidad);
      const precio = Number(detalle.precio);

      return {
        productoId: producto.id,
        productoNombre: producto.nombre,
        cantidad,
        precio,
        subtotal: cantidad * precio,
      };
    });

    const nuevaCompra = {
      id: Date.now(),
      proveedorId: proveedor.id,
      proveedorNombre: proveedor.nombre,
      proveedorIdentificacion: proveedor.identificacion,
      fecha,
      observaciones: observaciones.trim(),
      detalles: detallesCompra,
      total: detallesCompra.reduce(
        (suma, detalle) => suma + detalle.subtotal,
        0
      ),
    };

    setCompras((anteriores) => [nuevaCompra, ...anteriores]);
    limpiarFormulario();
    setMostrarFormulario(false);
  };

  const comprasFiltradas = compras.filter((compra) => {
    const termino = busqueda.toLowerCase();

    return (
      compra.proveedorNombre.toLowerCase().includes(termino) ||
      String(compra.id).includes(termino) ||
      compra.fecha.includes(termino)
    );
  });

  const totalInvertido = compras.reduce(
    (total, compra) => total + compra.total,
    0
  );

  const cantidadBolsas = compras.reduce(
    (total, compra) =>
      total +
      compra.detalles.reduce(
        (suma, detalle) => suma + detalle.cantidad,
        0
      ),
    0
  );

  return (
    <div className="page-content">
      <div className="page-heading">
        <div>
          <h1>Compras</h1>
          <p>Registra y consulta las compras realizadas a tus proveedores.</p>
        </div>

        <button
          className="primary-button"
          onClick={() => {
            limpiarFormulario();
            setMostrarFormulario(true);
          }}
        >
          + Registrar compra
        </button>
      </div>

      <div className="dashboard-cards">
        <div className="stat-card">
          <h3>Compras registradas</h3>
          <p>{compras.length}</p>
        </div>

        <div className="stat-card">
          <h3>Total invertido</h3>
          <p>{formatoCOP.format(totalInvertido)}</p>
        </div>

        <div className="stat-card">
          <h3>Bolsas compradas</h3>
          <p>{cantidadBolsas}</p>
        </div>
      </div>

      <div className="dashboard-section">
        <div className="products-toolbar">
          <input
            className="products-search"
            type="text"
            placeholder="Buscar por proveedor, número o fecha..."
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
          />
        </div>

        <div className="table-container">
          <table className="data-table">
            <thead>
              <tr>
                <th>N.º compra</th>
                <th>Fecha</th>
                <th>Proveedor</th>
                <th>Productos</th>
                <th>Total</th>
                <th>Acciones</th>
              </tr>
            </thead>

            <tbody>
              {comprasFiltradas.length > 0 ? (
                comprasFiltradas.map((compra) => (
                  <tr key={compra.id}>
                    <td>#{String(compra.id).slice(-6)}</td>
                    <td>{compra.fecha}</td>
                    <td>{compra.proveedorNombre}</td>
                    <td>{compra.detalles.length}</td>
                    <td>{formatoCOP.format(compra.total)}</td>
                    <td>
                      <button
                        className="edit-button"
                        onClick={() => setCompraSeleccionada(compra)}
                      >
                        Ver detalle
                      </button>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="6" className="empty-message">
                    {compras.length === 0
                      ? "Todavía no hay compras registradas."
                      : "No se encontraron compras."}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {mostrarFormulario && (
        <div className="modal-overlay">
          <div className="purchase-modal">
            <div className="modal-header">
              <div>
                <h2>Registrar compra</h2>
                <p>Ingresa la información de la compra.</p>
              </div>

              <button
                className="close-button"
                onClick={() => setMostrarFormulario(false)}
                type="button"
              >
                ×
              </button>
            </div>

            <form onSubmit={registrarCompra}>
              <div className="purchase-form-grid">
                <div className="form-group">
                  <label>Proveedor *</label>
                  <select
                    value={proveedorId}
                    onChange={(e) => setProveedorId(e.target.value)}
                    required
                  >
                    <option value="">Seleccionar proveedor</option>
                    {proveedoresActivos.map((proveedor) => (
                      <option key={proveedor.id} value={proveedor.id}>
                        {proveedor.nombre} - {proveedor.identificacion}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group">
                  <label>Fecha de compra *</label>
                  <input
                    type="date"
                    value={fecha}
                    onChange={(e) => setFecha(e.target.value)}
                    max={obtenerFechaActual()}
                    required
                  />
                </div>
              </div>

              <div className="purchase-details-heading">
                <h3>Productos de la compra</h3>
                <button
                  type="button"
                  className="secondary-button"
                  onClick={agregarDetalle}
                >
                  + Agregar producto
                </button>
              </div>

              {detalles.map((detalle, index) => (
                <div className="purchase-line" key={index}>
                  <div className="form-group">
                    <label>Producto *</label>
                    <select
                      value={detalle.productoId}
                      onChange={(e) =>
                        actualizarDetalle(index, "productoId", e.target.value)
                      }
                      required
                    >
                      <option value="">Seleccionar</option>
                      {productosActivos.map((producto) => (
                        <option key={producto.id} value={producto.id}>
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
                      placeholder="Ej. 50"
                      value={detalle.cantidad}
                      onChange={(e) =>
                        actualizarDetalle(index, "cantidad", e.target.value)
                      }
                      required
                    />
                  </div>

                  <div className="form-group">
                    <label>Precio por bolsa *</label>
                    <input
                      type="number"
                      min="1"
                      step="1"
                      placeholder="Ej. 25000"
                      value={detalle.precio}
                      onChange={(e) =>
                        actualizarDetalle(index, "precio", e.target.value)
                      }
                      required
                    />
                  </div>

                  <div className="purchase-line-total">
                    <label>Subtotal</label>
                    <strong>
                      {formatoCOP.format(calcularSubtotal(detalle) || 0)}
                    </strong>
                  </div>

                  <button
                    type="button"
                    className="remove-line-button"
                    onClick={() => eliminarDetalle(index)}
                    title="Eliminar producto"
                  >
                    ×
                  </button>
                </div>
              ))}

              <div className="form-group">
                <label>Observaciones</label>
                <textarea
                  rows="2"
                  value={observaciones}
                  onChange={(e) => setObservaciones(e.target.value)}
                  placeholder="Información adicional de la compra..."
                />
              </div>

              <div className="purchase-total">
                <span>Total de la compra</span>
                <strong>{formatoCOP.format(totalCompra)}</strong>
              </div>

              {error && <p className="form-error">{error}</p>}

              <div className="modal-actions">
                <button
                  type="button"
                  className="cancel-button"
                  onClick={() => setMostrarFormulario(false)}
                >
                  Cancelar
                </button>

                <button type="submit" className="primary-button">
                  Guardar compra
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {compraSeleccionada && (
        <div className="modal-overlay">
          <div className="purchase-modal">
            <div className="modal-header">
              <div>
                <h2>Detalle de compra</h2>
                <p>Compra #{String(compraSeleccionada.id).slice(-6)}</p>
              </div>

              <button
                className="close-button"
                onClick={() => setCompraSeleccionada(null)}
              >
                ×
              </button>
            </div>

            <div className="purchase-information">
              <p>
                <strong>Proveedor:</strong>{" "}
                {compraSeleccionada.proveedorNombre}
              </p>
              <p>
                <strong>Identificación:</strong>{" "}
                {compraSeleccionada.proveedorIdentificacion}
              </p>
              <p>
                <strong>Fecha:</strong> {compraSeleccionada.fecha}
              </p>
              {compraSeleccionada.observaciones && (
                <p>
                  <strong>Observaciones:</strong>{" "}
                  {compraSeleccionada.observaciones}
                </p>
              )}
            </div>

            <div className="table-container">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Producto</th>
                    <th>Bolsas</th>
                    <th>Precio por bolsa</th>
                    <th>Subtotal</th>
                  </tr>
                </thead>

                <tbody>
                  {compraSeleccionada.detalles.map((detalle, index) => (
                    <tr key={index}>
                      <td>{detalle.productoNombre}</td>
                      <td>{detalle.cantidad}</td>
                      <td>{formatoCOP.format(detalle.precio)}</td>
                      <td>{formatoCOP.format(detalle.subtotal)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="purchase-total">
              <span>Total de la compra</span>
              <strong>
                {formatoCOP.format(compraSeleccionada.total)}
              </strong>
            </div>

            <div className="modal-actions">
              <button
                className="cancel-button"
                onClick={() => setCompraSeleccionada(null)}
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

export default Compras;