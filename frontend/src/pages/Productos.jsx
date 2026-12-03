
import { useState } from "react";

const productosIniciales = [
  {
    id: 1,
    codigo: "PLA-001",
    nombre: "Plátano hartón",
    descripcion: "Plátano de tamaño grande",
    stockMinimo: 30,
    existencias: 120,
    activo: true,
  },
  {
    id: 2,
    codigo: "PLA-002",
    nombre: "Plátano dominico",
    descripcion: "Plátano de tamaño mediano",
    stockMinimo: 25,
    existencias: 85,
    activo: true,
  },
  {
    id: 3,
    codigo: "PLA-003",
    nombre: "Plátano guayabo",
    descripcion: "Plátano de tamaño pequeño",
    stockMinimo: 20,
    existencias: 15,
    activo: true,
  },
];

const formularioInicial = {
  codigo: "",
  nombre: "",
  descripcion: "",
  stockMinimo: "",
};

function Productos() {
  const [productos, setProductos] = useState(productosIniciales);
  const [formulario, setFormulario] = useState(formularioInicial);
  const [productoEditando, setProductoEditando] = useState(null);
  const [modalAbierto, setModalAbierto] = useState(false);
  const [busqueda, setBusqueda] = useState("");
  const [mensaje, setMensaje] = useState("");

  // Abrir formulario para registrar un producto
  function abrirRegistro() {
    setFormulario(formularioInicial);
    setProductoEditando(null);
    setModalAbierto(true);
    setMensaje("");
  }

  // Abrir formulario para editar un producto
  function abrirEdicion(producto) {
    setFormulario({
      codigo: producto.codigo,
      nombre: producto.nombre,
      descripcion: producto.descripcion,
      stockMinimo: String(producto.stockMinimo),
    });

    setProductoEditando(producto.id);
    setModalAbierto(true);
    setMensaje("");
  }

  // Actualizar los campos del formulario
  function manejarCambio(event) {
    const { name, value } = event.target;

    setFormulario((anterior) => ({
      ...anterior,
      [name]: value,
    }));
  }

  // Crear o actualizar un producto
  function guardarProducto(event) {
    event.preventDefault();

    const codigo = formulario.codigo.trim();
    const nombre = formulario.nombre.trim();
    const descripcion = formulario.descripcion.trim();
    const stockMinimo = Number(formulario.stockMinimo);

    if (!codigo || !nombre || !formulario.stockMinimo.trim()) {
      setMensaje("Completa los campos obligatorios.");
      return;
    }

    if (!Number.isInteger(stockMinimo) || stockMinimo < 0) {
      setMensaje("El stock mínimo debe ser un número entero mayor o igual a cero.");
      return;
    }

    const codigoDuplicado = productos.some(
      (producto) =>
        producto.codigo.toLowerCase() === codigo.toLowerCase() &&
        producto.id !== productoEditando
    );

    if (codigoDuplicado) {
      setMensaje("Ya existe un producto con ese código.");
      return;
    }

    if (productoEditando !== null) {
      setProductos((anteriores) =>
        anteriores.map((producto) =>
          producto.id === productoEditando
            ? {
                ...producto,
                codigo,
                nombre,
                descripcion,
                stockMinimo,
              }
            : producto
        )
      );
    } else {
      const nuevoProducto = {
        id: Date.now(),
        codigo,
        nombre,
        descripcion,
        stockMinimo,
        existencias: 0,
        activo: true,
      };

      setProductos((anteriores) => [...anteriores, nuevoProducto]);
    }

    setModalAbierto(false);
    setFormulario(formularioInicial);
    setProductoEditando(null);
    setMensaje("");
  }

  // Activar o desactivar un producto
  function cambiarEstado(id) {
    setProductos((anteriores) =>
      anteriores.map((producto) =>
        producto.id === id
          ? { ...producto, activo: !producto.activo }
          : producto
      )
    );
  }

  // Filtrar productos por código o nombre
  const productosFiltrados = productos.filter((producto) => {
    const termino = busqueda.toLowerCase();

    return (
      producto.nombre.toLowerCase().includes(termino) ||
      producto.codigo.toLowerCase().includes(termino)
    );
  });

  const activos = productos.filter((producto) => producto.activo).length;

  return (
    <section className="productos-page">
      <div className="page-title">
        <h1>Productos</h1>
        <p>Administra el catálogo de productos de Fuente de Oro.</p>
      </div>

      {/* Indicadores */}
      <div className="dashboard-cards">
        <article className="stat-card">
          <span>Total de productos</span>
          <h2>{productos.length}</h2>
          <small>Registros del catálogo</small>
        </article>

        <article className="stat-card">
          <span>Productos activos</span>
          <h2>{activos}</h2>
          <small>Disponibles para operaciones</small>
        </article>

        <article className="stat-card">
          <span>Productos inactivos</span>
          <h2>{productos.length - activos}</h2>
          <small>Deshabilitados</small>
        </article>
      </div>

      {/* Tabla de productos */}
      <div className="table-container">
        <div className="products-toolbar">
          <div>
            <h2>Listado de productos</h2>
            <p>Consulta y administra los productos registrados.</p>
          </div>

          <button className="primary-button" onClick={abrirRegistro}>
            + Nuevo producto
          </button>
        </div>

        <div className="products-search">
          <input
            type="text"
            placeholder="Buscar por código o nombre..."
            value={busqueda}
            onChange={(event) => setBusqueda(event.target.value)}
          />
        </div>

        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Código</th>
                <th>Producto</th>
                <th>Existencias</th>
                <th>Stock mínimo</th>
                <th>Estado</th>
                <th>Acciones</th>
              </tr>
            </thead>

            <tbody>
              {productosFiltrados.map((producto) => (
                <tr key={producto.id}>
                  <td>{producto.codigo}</td>
                  <td>
                    <strong>{producto.nombre}</strong>
                    <small className="product-description">
                      {producto.descripcion}
                    </small>
                  </td>
                  <td>{producto.existencias} bolsas</td>
                  <td>{producto.stockMinimo} bolsas</td>
                  <td>
                    <span
                      className={`status ${
                        producto.activo
                          ? "status-active"
                          : "status-inactive"
                      }`}
                    >
                      {producto.activo ? "Activo" : "Inactivo"}
                    </span>
                  </td>
                  <td>
                    <div className="action-buttons">
                      <button
                        className="edit-button"
                        onClick={() => abrirEdicion(producto)}
                      >
                        Editar
                      </button>

                      <button
                        className="toggle-button"
                        onClick={() => cambiarEstado(producto.id)}
                      >
                        {producto.activo ? "Desactivar" : "Activar"}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}

              {productosFiltrados.length === 0 && (
                <tr>
                  <td colSpan="6" className="empty-message">
                    No se encontraron productos.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Formulario de registro y edición */}
      {modalAbierto && (
        <div className="modal-overlay">
          <div className="product-modal">
            <div className="modal-header">
              <div>
                <h2>
                  {productoEditando !== null
                    ? "Editar producto"
                    : "Registrar producto"}
                </h2>
                <p>Ingresa la información del producto.</p>
              </div>

              <button
                className="close-button"
                onClick={() => setModalAbierto(false)}
              >
                ×
              </button>
            </div>

            <form onSubmit={guardarProducto}>
              <div className="form-group">
                <label>Código del producto *</label>
                <input
                  name="codigo"
                  value={formulario.codigo}
                  onChange={manejarCambio}
                  placeholder="Ej. PLA-004"
                  required
                />
              </div>

              <div className="form-group">
                <label>Nombre del producto *</label>
                <input
                  name="nombre"
                  value={formulario.nombre}
                  onChange={manejarCambio}
                  placeholder="Ej. Plátano hartón"
                  required
                />
              </div>

              <div className="form-group">
                <label>Descripción</label>
                <textarea
                  name="descripcion"
                  value={formulario.descripcion}
                  onChange={manejarCambio}
                  placeholder="Descripción del producto"
                  rows="3"
                />
              </div>

              <div className="form-group">
                <label>Stock mínimo (bolsas) *</label>
                <input
                  type="number"
                  name="stockMinimo"
                  min="0"
                  step="1"
                  value={formulario.stockMinimo}
                  onChange={manejarCambio}
                  placeholder="Ej. 30"
                  required
                />
              </div>

              {mensaje && (
                <p className="form-error">{mensaje}</p>
              )}

              <div className="modal-actions">
                <button
                  type="button"
                  className="cancel-button"
                  onClick={() => setModalAbierto(false)}
                >
                  Cancelar
                </button>

                <button type="submit" className="primary-button">
                  {productoEditando !== null
                    ? "Guardar cambios"
                    : "Registrar producto"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </section>
  );
}

export default Productos;
