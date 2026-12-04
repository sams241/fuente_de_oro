
import { Routes, Route } from "react-router-dom";

import Sidebar from "./components/Sidebar";
import Header from "./components/Header";

import Dashboard from "./pages/Dashboard";
import Productos from "./pages/Productos";
import PaginaEnConstruccion from "./pages/PaginaEnConstruccion";
import Proveedores from "./pages/Proveedores";
import Tiendas from "./pages/Tiendas";
import Compras from "./pages/Compras";
import Pedidos from "./pages/Pedidos";
import Entregas from "./pages/Entregas";
import Movimientos from "./pages/Movimientos";

function App() {
  return (
    <div className="app-layout">
      <Sidebar />

      <main className="main-content">
        <Header />

        <div className="page-content">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/productos" element={<Productos />} />

            <Route
              path="/proveedores"
              element={<Proveedores />}
            />

            <Route
              path="/tiendas"
              element={<Tiendas titulo="Tiendas" />}
            />

            <Route
              path="/compras"
              element={<Compras titulo="Compras" />}
            />

            <Route
              path="/pedidos"
              element={<Pedidos titulo="Pedidos" />}
            />

            <Route
              path="/entregas"
              element={<Entregas titulo="Entregas" />}
            />

            <Route path="/movimientos" element={<Movimientos />} />
            
          </Routes>
        </div>
      </main>
    </div>
  );
}

export default App;