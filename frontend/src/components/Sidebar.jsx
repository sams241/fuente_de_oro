
import { NavLink } from "react-router-dom";

const menuItems = [
  { name: "Dashboard", path: "/" },
  { name: "Productos", path: "/productos" },
  { name: "Proveedores", path: "/proveedores" },
  { name: "Tiendas", path: "/tiendas" },
  { name: "Compras", path: "/compras" },
  { name: "Pedidos", path: "/pedidos" },
  { name: "Entregas", path: "/entregas" },
  {name: "Movimientos", path: "/movimientos" },
];

function Sidebar() {
  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <h2>FUENTE DE ORO</h2>
        <span>Sistema de inventarios</span>
      </div>

      <nav className="sidebar-nav">
        {menuItems.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            end={item.path === "/"}
            className={({ isActive }) =>
              isActive ? "nav-link active" : "nav-link"
            }
          >
            {item.name}
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-footer">
        <span>Gestión de inventario</span>
        <small>Versión 1.0</small>
      </div>
    </aside>
  );
}

export default Sidebar;
