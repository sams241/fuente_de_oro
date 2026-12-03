
function Header() {
  return (
    <header className="header">
      <div>
        <h2>Panel administrativo</h2>
        <p>Bienvenido al sistema de gestión de inventarios</p>
      </div>

      <div className="header-user">
        <div className="user-avatar">A</div>
        <div>
          <strong>Administrador</strong>
          <small>Usuario del sistema</small>
        </div>
      </div>
    </header>
  );
}

export default Header;
