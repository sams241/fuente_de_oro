import { Navigate, Outlet, useLocation } from "react-router-dom";
import { PantallaDeCarga } from "../components/ui/Feedback.jsx";
import { useAuth } from "./AuthContext.jsx";

/** Protege un grupo de rutas: sin sesión, lleva al login y, tras entrar, regresa a donde iba. */
export default function RequireAuth() {
  const { estado } = useAuth();
  const ubicacion = useLocation();
  if (estado === "verificando") return <PantallaDeCarga texto="Abriendo tu sesión…" />;
  if (estado === "anonimo") return <Navigate to="/login" replace state={{ desde: ubicacion.pathname }} />;
  return <Outlet />;
}
