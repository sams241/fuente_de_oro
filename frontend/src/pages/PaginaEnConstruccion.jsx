
function PaginaEnConstruccion({ titulo }) {
  return (
    <section>
      <div className="page-title">
        <h1>{titulo}</h1>
        <p>Administración de {titulo.toLowerCase()}.</p>
      </div>

      <div className="dashboard-section">
        <h2>Sección en desarrollo</h2>
        <p>
          Próximamente encontrarás aquí las herramientas para gestionar esta
          sección de Fuente de Oro.
        </p>
      </div>
    </section>
  );
}

export default PaginaEnConstruccion;
