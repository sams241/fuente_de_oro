
function Dashboard() {
  return (
    <section className="dashboard">
      <div className="page-title">
        <h1>Dashboard</h1>
        <p>Resumen general de Fuente de Oro</p>
      </div>

      <div className="dashboard-cards">
        <article className="stat-card">
          <span>Productos registrados</span>
          <h2>0</h2>
          <small>Productos en el sistema</small>
        </article>

        <article className="stat-card">
          <span>Existencias actuales</span>
          <h2>0 bolsas</h2>
          <small>Inventario disponible</small>
        </article>

        <article className="stat-card">
          <span>Pedidos pendientes</span>
          <h2>0</h2>
          <small>Pedidos por entregar</small>
        </article>

        <article className="stat-card">
          <span>Entregas realizadas</span>
          <h2>0</h2>
          <small>Entregas registradas</small>
        </article>
      </div>

      <div className="dashboard-section">
        <h2>Actividad reciente</h2>
        <p>Aún no hay movimientos registrados.</p>
      </div>
    </section>
  );
}

export default Dashboard;
