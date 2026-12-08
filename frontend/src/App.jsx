import { Route, Routes } from "react-router-dom";
import RequireAuth from "./auth/RequireAuth.jsx";
import { CATALOGOS } from "./catalogos/config.js";
import AppLayout from "./layout/AppLayout.jsx";
import CatalogosHub from "./pages/catalogos/Hub.jsx";
import CatalogoFormulario from "./pages/catalogos/Formulario.jsx";
import CatalogoLista from "./pages/catalogos/Lista.jsx";
import Existencias from "./pages/Existencias.jsx";
import Home from "./pages/Home.jsx";
import Login from "./pages/Login.jsx";
import NotFound from "./pages/NotFound.jsx";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<RequireAuth />}>
        <Route element={<AppLayout />}>
          <Route index element={<Home />} />
          <Route path="existencias" element={<Existencias />} />
          <Route path="catalogos" element={<CatalogosHub />} />
          {CATALOGOS.map((config) => [
            <Route key={`${config.ruta}-lista`} path={`catalogos/${config.ruta}`} element={<CatalogoLista config={config} />} />,
            <Route key={`${config.ruta}-nuevo`} path={`catalogos/${config.ruta}/nuevo`} element={<CatalogoFormulario config={config} nuevo />} />,
            <Route key={`${config.ruta}-editar`} path={`catalogos/${config.ruta}/:id`} element={<CatalogoFormulario config={config} />} />,
          ])}
          <Route path="*" element={<NotFound />} />
        </Route>
      </Route>
    </Routes>
  );
}
