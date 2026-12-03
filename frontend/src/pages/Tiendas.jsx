
import { useState } from "react";

const tiendasIniciales = [
  {
    id: 1,
    identificacion: "901123456",
    nombre: "Tienda La Esperanza",
    responsable: "Jorge Martínez",
    telefono: "3104567890",
    correo: "esperanza@email.com",
    direccion: "Barrio Centro, Funza",
    activo: true,
  },
  {
    id: 2,
    identificacion: "1023456789",
    nombre: "Minimercado El Progreso",
    responsable: "María Rodríguez",
    telefono: "3205678901",
    correo: "progreso@email.com",
    direccion: "Barrio Villa Paola, Funza",
    activo: true,
  },
  {
    id: 3,
    identificacion: "900456789",
    nombre: "Comercializadora San José",
    responsable: "Andrés Gómez",
    telefono: "3156789012",
    correo: "sanjose@email.com",
    direccion: "Madrid, Cundinamarca",
    activo: false,
  },
];

const formularioInicial = {
  identificacion: "",
  nombre: "",
  responsable: "",
  telefono: "",
  correo: "",
  direccion: "",
};

function Tiendas() {
  const [tiendas, setTiendas] = useState(tiendasIniciales);
  const [formulario, setFormulario] = useState(formularioInicial);
  const [tiendaEditando, setTiendaEditando] = useState(null);
  const [modalAbierto, setModalAbierto] = useState(false);
  const [busqueda, setBusqueda] = useState("");
  const [filtroEstado, setFiltroEstado] = useState("todos");
  const [mensaje, setMensaje] = useState("");

  // Abrir formulario de registro
  function abrirRegistro() {
    setFormulario(formularioInicial);
    setTiendaEditando(null);
    setMensaje("");
    setModalAbierto(true);
  }

  // Abrir formulario de edición
  function abrirEdicion(tienda) {
    setFormulario({
      identificacion: tienda.identificacion,
      nombre: tienda.nombre,
      responsable: tienda.responsable,
      telefono: tienda.telefono,
      correo: tienda.correo,
      direccion: tienda.direccion,
    });

    setTiendaEditando(tienda.id);
    setMensaje("");
    setModalAbierto(true);
  }

  // Actualizar campos
  function manejarCambio(event) {
    const { name, value } = event.target;

    setFormulario((anterior) => ({
      ...anterior,
      [name]: value,
    }));
  }

  // Crear o actualizar tienda
  function guardarTienda(event) {
    event.preventDefault();

    const identificacion = formulario.identificacion.trim();
    const nombre = formulario.nombre.trim();

    if (!identificacion || !nombre) {
      setMensaje("Completa los campos obligatorios.");
      return;
    }

    const duplicada = tiendas.some(
      (tienda) =>
        tienda.identificacion === identificacion &&
        tienda.id !== tiendaEditando
    );

    if (duplicada) {
      setMensaje("Ya existe una tienda con esa identificación.");
      return;
    }

    if (tiendaEditando !== null) {
      setTiendas((anteriores) =>
        anteriores.map((tienda) =>
          tienda.id === tiendaEditando
            ? {
                ...tienda,
                ...formulario,
                identificacion,
                nombre,
              }
            : tienda
        )
      );
    } else {
      const nuevaTienda = {
        id: Date.now(),
        ...formulario,
        identificacion,
        nombre,
        activo: true,
      };

      setTiendas((anteriores) => [...anteriores, nuevaTienda]);
    }

    setModalAbierto(false);
    setFormulario(formularioInicial);
    setTiendaEditando(null);
    setMensaje("");
  }

  // Activar o desactivar tienda
  function cambiarEstado(id) {
    setTiendas((anteriores) =>
      anteriores.map((tienda) =>
        tienda.id === id
          ? { ...tienda, activo: !tienda.activo }
          : tienda
      )
    );
  }

  // Búsqueda y filtros
  const tiendasFiltradas = tiendas.filter((tienda) => {
    const termino = busqueda.toLowerCase();

    const coincideBusqueda =
      tienda.nombre.toLowerCase().includes(termino) ||
      tienda.identificacion.toLowerCase().includes(termino) ||
      tienda.responsable.toLowerCase().includes(termino);

    const coincideEstado =
      filtroEstado === "todos" ||
      (filtroEstado === "activos" && tienda.activo) ||
      (filtroEstado === "inactivos" && !tienda.activo);

    return coincideBusqueda && coincideEstado;
  });

  const activas = tiendas.filter((tienda) => tienda.activo).length;

  return (
    <section>
      <div className="page-title">
        <h1>Tiendas</h1>
        <p>Administra los establecimientos clientes de Fuente de Oro.</p>
      </div>

      {/* Indicadores */}
      <div className="dashboard-cards">
        <article className="stat-card">
          <span>Total de tiendas</span>
          <h2>{tiendas.length}</h2>
          <small>Establecimientos registrados</small>
        </article>

        <article className="stat-card">
          <span>Tiendas activas</span>
          <h2>{activas}</h2>
          <small>Habilitadas para realizar pedidos</small>
        </article>

        <article className="stat-card">
          <span>Tiendas inactivas</span>
          <h2>{tiendas.length - activas}</h2>
          <small>Establecimientos deshabilitados</small>
        </article>
      </div>

      {/* Listado */}
      <div className="table-container">
        <div className="products-toolbar">
          <div>
            <h2>Listado de tiendas</h2>
            <p>Consulta y administra los establecimientos registrados.</p>
          </div>

          <button className="primary-button" onClick={abrirRegistro}>
            + Nueva tienda
          </button>
        </div>

        <div className="provider-filters">
          <input
            type="text"
            placeholder="Buscar por tienda, identificación o responsable..."
            value={busqueda}
            onChange={(event) => setBusqueda(event.target.value)}
          />

          <select
            value={filtroEstado}
            onChange={(event) => setFiltroEstado(event.target.value)}
          >
            <option value="todos">Todas las tiendas</option>
            <option value="activos">Activas</option>
            <option value="inactivos">Inactivas</option>
          </select>
        </div>

        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Identificación</th>
                <th>Establecimiento</th>
                <th>Responsable</th>
                <th>Teléfono</th>
                <th>Estado</th>
                <th>Acciones</th>
              </tr>
            </thead>

            <tbody>
              {tiendasFiltradas.map((tienda) => (
                <tr key={tienda.id}>
                  <td>{tienda.identificacion}</td>

                  <td>
                    <strong>{tienda.nombre}</strong>
                    <small className="product-description">
                      {tienda.direccion}
                    </small>
                  </td>

                  <td>{tienda.responsable || "No registrado"}</td>
                  <td>{tienda.telefono || "No registrado"}</td>

                  <td>
                    <span
                      className={`status ${
                        tienda.activo
                          ? "status-active"
                          : "status-inactive"
                      }`}
                    >
                      {tienda.activo ? "Activa" : "Inactiva"}
                    </span>
                  </td>

                  <td>
                    <div className="action-buttons">
                      <button
                        className="edit-button"
                        onClick={() => abrirEdicion(tienda)}
                      >
                        Editar
                      </button>

                      <button
                        className="toggle-button"
                        onClick={() => cambiarEstado(tienda.id)}
                      >
                        {tienda.activo ? "Desactivar" : "Activar"}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}

              {tiendasFiltradas.length === 0 && (
                <tr>
                  <td colSpan="6" className="empty-message">
                    No se encontraron tiendas.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Modal de registro y edición */}
      {modalAbierto && (
        <div className="modal-overlay">
          <div className="product-modal">
            <div className="modal-header">
              <div>
                <h2>
                  {tiendaEditando !== null
                    ? "Editar tienda"
                    : "Registrar tienda"}
                </h2>
                <p>Ingresa la información del establecimiento.</p>
              </div>

              <button
                className="close-button"
                onClick={() => setModalAbierto(false)}
              >
                ×
              </button>
            </div>

            <form onSubmit={guardarTienda}>
              <div className="form-group">
                <label>Identificación *</label>
                <input
                  name="identificacion"
                  value={formulario.identificacion}
                  onChange={manejarCambio}
                  placeholder="NIT o documento"
                  required
                />
              </div>

              <div className="form-group">
                <label>Nombre del establecimiento *</label>
                <input
                  name="nombre"
                  value={formulario.nombre}
                  onChange={manejarCambio}
                  placeholder="Nombre de la tienda"
                  required
                />
              </div>

              <div className="form-group">
                <label>Responsable o contacto</label>
                <input
                  name="responsable"
                  value={formulario.responsable}
                  onChange={manejarCambio}
                  placeholder="Nombre del responsable"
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
                <label>Dirección</label>
                <input
                  name="direccion"
                  value={formulario.direccion}
                  onChange={manejarCambio}
                  placeholder="Dirección o ubicación"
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
                  {tiendaEditando !== null
                    ? "Guardar cambios"
                    : "Registrar tienda"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </section>
  );
}

export default Tiendas;
