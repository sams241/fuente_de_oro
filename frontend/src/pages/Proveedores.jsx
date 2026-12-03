
import { useState } from "react";

const proveedoresIniciales = [
  {
    id: 1,
    identificacion: "900123456",
    tipoIdentificacion: "NIT",
    nombre: "Distribuidora Llanera S.A.S.",
    telefono: "3104567890",
    correo: "contacto@distribuidora.com",
    direccion: "Villavicencio, Meta",
    activo: true,
  },
  {
    id: 2,
    identificacion: "1023456789",
    tipoIdentificacion: "CC",
    nombre: "Carlos Rodríguez",
    telefono: "3205678901",
    correo: "carlos@email.com",
    direccion: "Acacías, Meta",
    activo: true,
  },
  {
    id: 3,
    identificacion: "901234567",
    tipoIdentificacion: "NIT",
    nombre: "Comercializadora del Llano",
    telefono: "3156789012",
    correo: "ventas@comercializadora.com",
    direccion: "Granada, Meta",
    activo: false,
  },
];

const formularioInicial = {
  tipoIdentificacion: "NIT",
  identificacion: "",
  nombre: "",
  telefono: "",
  correo: "",
  direccion: "",
};

function Proveedores() {
  const [proveedores, setProveedores] = useState(proveedoresIniciales);
  const [formulario, setFormulario] = useState(formularioInicial);
  const [proveedorEditando, setProveedorEditando] = useState(null);
  const [modalAbierto, setModalAbierto] = useState(false);
  const [busqueda, setBusqueda] = useState("");
  const [filtroEstado, setFiltroEstado] = useState("todos");
  const [mensaje, setMensaje] = useState("");

  // Abrir formulario de registro
  function abrirRegistro() {
    setFormulario(formularioInicial);
    setProveedorEditando(null);
    setMensaje("");
    setModalAbierto(true);
  }

  // Abrir formulario de edición
  function abrirEdicion(proveedor) {
    setFormulario({
      tipoIdentificacion: proveedor.tipoIdentificacion,
      identificacion: proveedor.identificacion,
      nombre: proveedor.nombre,
      telefono: proveedor.telefono,
      correo: proveedor.correo,
      direccion: proveedor.direccion,
    });

    setProveedorEditando(proveedor.id);
    setMensaje("");
    setModalAbierto(true);
  }

  // Manejar cambios en los campos
  function manejarCambio(event) {
    const { name, value } = event.target;

    setFormulario((anterior) => ({
      ...anterior,
      [name]: value,
    }));
  }

  // Guardar proveedor
  function guardarProveedor(event) {
    event.preventDefault();

    const identificacion = formulario.identificacion.trim();
    const nombre = formulario.nombre.trim();
    const correo = formulario.correo.trim();

    if (!identificacion || !nombre) {
      setMensaje("Completa los campos obligatorios.");
      return;
    }

    const duplicado = proveedores.some(
      (proveedor) =>
        proveedor.tipoIdentificacion === formulario.tipoIdentificacion &&
        proveedor.identificacion === identificacion &&
        proveedor.id !== proveedorEditando
    );

    if (duplicado) {
      setMensaje("Ya existe un proveedor con esa identificación.");
      return;
    }

    if (proveedorEditando !== null) {
      setProveedores((anteriores) =>
        anteriores.map((proveedor) =>
          proveedor.id === proveedorEditando
            ? {
                ...proveedor,
                ...formulario,
                identificacion,
                nombre,
                correo,
              }
            : proveedor
        )
      );
    } else {
      const nuevoProveedor = {
        id: Date.now(),
        ...formulario,
        identificacion,
        nombre,
        correo,
        activo: true,
      };

      setProveedores((anteriores) => [
        ...anteriores,
        nuevoProveedor,
      ]);
    }

    setModalAbierto(false);
    setFormulario(formularioInicial);
    setProveedorEditando(null);
    setMensaje("");
  }

  // Activar o desactivar proveedor
  function cambiarEstado(id) {
    setProveedores((anteriores) =>
      anteriores.map((proveedor) =>
        proveedor.id === id
          ? { ...proveedor, activo: !proveedor.activo }
          : proveedor
      )
    );
  }

  // Filtrar proveedores
  const proveedoresFiltrados = proveedores.filter((proveedor) => {
    const termino = busqueda.toLowerCase();

    const coincideBusqueda =
      proveedor.nombre.toLowerCase().includes(termino) ||
      proveedor.identificacion.toLowerCase().includes(termino);

    const coincideEstado =
      filtroEstado === "todos" ||
      (filtroEstado === "activos" && proveedor.activo) ||
      (filtroEstado === "inactivos" && !proveedor.activo);

    return coincideBusqueda && coincideEstado;
  });

  const activos = proveedores.filter((p) => p.activo).length;

  return (
    <section>
      <div className="page-title">
        <h1>Proveedores</h1>
        <p>Administra los proveedores de Fuente de Oro.</p>
      </div>

      {/* Indicadores */}
      <div className="dashboard-cards">
        <article className="stat-card">
          <span>Total de proveedores</span>
          <h2>{proveedores.length}</h2>
          <small>Registros del sistema</small>
        </article>

        <article className="stat-card">
          <span>Proveedores activos</span>
          <h2>{activos}</h2>
          <small>Habilitados para compras</small>
        </article>

        <article className="stat-card">
          <span>Proveedores inactivos</span>
          <h2>{proveedores.length - activos}</h2>
          <small>Deshabilitados</small>
        </article>
      </div>

      {/* Tabla */}
      <div className="table-container">
        <div className="products-toolbar">
          <div>
            <h2>Listado de proveedores</h2>
            <p>Consulta y administra los proveedores registrados.</p>
          </div>

          <button className="primary-button" onClick={abrirRegistro}>
            + Nuevo proveedor
          </button>
        </div>

        <div className="provider-filters">
          <input
            type="text"
            placeholder="Buscar por nombre o identificación..."
            value={busqueda}
            onChange={(event) => setBusqueda(event.target.value)}
          />

          <select
            value={filtroEstado}
            onChange={(event) => setFiltroEstado(event.target.value)}
          >
            <option value="todos">Todos los proveedores</option>
            <option value="activos">Activos</option>
            <option value="inactivos">Inactivos</option>
          </select>
        </div>

        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Identificación</th>
                <th>Proveedor</th>
                <th>Teléfono</th>
                <th>Correo</th>
                <th>Estado</th>
                <th>Acciones</th>
              </tr>
            </thead>

            <tbody>
              {proveedoresFiltrados.map((proveedor) => (
                <tr key={proveedor.id}>
                  <td>
                    {proveedor.tipoIdentificacion} {proveedor.identificacion}
                  </td>
                  <td>
                    <strong>{proveedor.nombre}</strong>
                    <small className="product-description">
                      {proveedor.direccion}
                    </small>
                  </td>
                  <td>{proveedor.telefono || "No registrado"}</td>
                  <td>{proveedor.correo || "No registrado"}</td>
                  <td>
                    <span
                      className={`status ${
                        proveedor.activo
                          ? "status-active"
                          : "status-inactive"
                      }`}
                    >
                      {proveedor.activo ? "Activo" : "Inactivo"}
                    </span>
                  </td>
                  <td>
                    <div className="action-buttons">
                      <button
                        className="edit-button"
                        onClick={() => abrirEdicion(proveedor)}
                      >
                        Editar
                      </button>

                      <button
                        className="toggle-button"
                        onClick={() => cambiarEstado(proveedor.id)}
                      >
                        {proveedor.activo ? "Desactivar" : "Activar"}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}

              {proveedoresFiltrados.length === 0 && (
                <tr>
                  <td colSpan="6" className="empty-message">
                    No se encontraron proveedores.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Modal */}
      {modalAbierto && (
        <div className="modal-overlay">
          <div className="product-modal">
            <div className="modal-header">
              <div>
                <h2>
                  {proveedorEditando !== null
                    ? "Editar proveedor"
                    : "Registrar proveedor"}
                </h2>
                <p>Ingresa los datos del proveedor.</p>
              </div>

              <button
                className="close-button"
                onClick={() => setModalAbierto(false)}
              >
                ×
              </button>
            </div>

            <form onSubmit={guardarProveedor}>
              <div className="form-group">
                <label>Tipo de identificación *</label>
                <select
                  name="tipoIdentificacion"
                  value={formulario.tipoIdentificacion}
                  onChange={manejarCambio}
                >
                  <option value="NIT">NIT</option>
                  <option value="CC">Cédula de ciudadanía</option>
                </select>
              </div>

              <div className="form-group">
                <label>Número de identificación *</label>
                <input
                  name="identificacion"
                  value={formulario.identificacion}
                  onChange={manejarCambio}
                  placeholder="Número de identificación"
                  required
                />
              </div>

              <div className="form-group">
                <label>Nombre o razón social *</label>
                <input
                  name="nombre"
                  value={formulario.nombre}
                  onChange={manejarCambio}
                  placeholder="Nombre del proveedor"
                  required
                />
              </div>

              <div className="form-group">
                <label>Teléfono</label>
                <input
                  name="telefono"
                  value={formulario.telefono}
                  onChange={manejarCambio}
                  placeholder="Número de contacto"
                />
              </div>

              <div className="form-group">
                <label>Correo electrónico</label>
                <input
                  type="email"
                  name="correo"
                  value={formulario.correo}
                  onChange={manejarCambio}
                  placeholder="correo@ejemplo.com"
                />
              </div>

              <div className="form-group">
                <label>Dirección o ubicación</label>
                <input
                  name="direccion"
                  value={formulario.direccion}
                  onChange={manejarCambio}
                  placeholder="Ciudad o dirección"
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
                  {proveedorEditando !== null
                    ? "Guardar cambios"
                    : "Registrar proveedor"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </section>
  );
}

export default Proveedores;
