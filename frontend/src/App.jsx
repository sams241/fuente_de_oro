import { Route, Routes } from "react-router-dom";
import RequireAuth from "./auth/RequireAuth.jsx";
import AppLayout from "./layout/AppLayout.jsx";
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
          <Route path="*" element={<NotFound />} />
        </Route>
      </Route>
    </Routes>
  );
}
