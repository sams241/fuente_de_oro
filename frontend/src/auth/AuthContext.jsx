import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { login as apiLogin, obtenerSesion } from "../api/auth.js";
import { setAlSesionInvalida, setProveedorDeToken } from "../api/client.js";
import { borrarSesion, guardarSesion, leerSesion } from "./storage.js";

const AuthContext = createContext(null);

/**
 * Estados de la sesión:
 *  - "verificando": al abrir la app, se comprueba con el servidor que el token guardado siga sirviendo;
 *  - "autenticado" / "anonimo".
 * `aviso` es un mensaje para la pantalla de login (p. ej. "La sesión venció").
 */
export function AuthProvider({ children }) {
  const [estado, setEstado] = useState("verificando");
  const [usuario, setUsuario] = useState(null);
  const [aviso, setAviso] = useState(null);
  const sesionRef = useRef(null);

  const cerrarSesion = useCallback((mensaje = null) => {
    sesionRef.current = null;
    borrarSesion();
    setUsuario(null);
    setAviso(mensaje);
    setEstado("anonimo");
  }, []);

  // El cliente HTTP pide el token y avisa cuando el servidor lo rechaza.
  useEffect(() => {
    setProveedorDeToken(() => sesionRef.current?.token ?? null);
    setAlSesionInvalida((error) =>
      cerrarSesion(error.code === "token_expired" ? "La sesión venció. Inicia sesión de nuevo." : "Tu sesión ya no es válida. Inicia sesión de nuevo."),
    );
    return () => {
      setProveedorDeToken(null);
      setAlSesionInvalida(null);
    };
  }, [cerrarSesion]);

  // Al abrir la app: ¿hay una sesión guardada y sigue valiendo?
  useEffect(() => {
    const guardada = leerSesion();
    if (!guardada) {
      setEstado("anonimo");
      return;
    }
    sesionRef.current = guardada;
    let activo = true;
    obtenerSesion()
      .then((me) => {
        if (!activo) return;
        setUsuario(me.nombre_usuario);
        setEstado("autenticado");
      })
      .catch((error) => {
        if (!activo || error?.status === 401) return; // 401: el cliente ya cerró la sesión
        // Sin conexión al abrir: se confía en la sesión guardada (aún vigente) y cada pantalla mostrará su propio error.
        setUsuario(guardada.usuario ?? null);
        setEstado("autenticado");
      });
    return () => {
      activo = false;
    };
  }, []);

  // Al volver a la app (p. ej. tras horas en segundo plano en el celular), comprobar que no haya vencido.
  useEffect(() => {
    function alVolver() {
      if (document.visibilityState === "visible" && sesionRef.current && !leerSesion()) {
        cerrarSesion("La sesión venció. Inicia sesión de nuevo.");
      }
    }
    document.addEventListener("visibilitychange", alVolver);
    window.addEventListener("focus", alVolver);
    return () => {
      document.removeEventListener("visibilitychange", alVolver);
      window.removeEventListener("focus", alVolver);
    };
  }, [cerrarSesion]);

  const iniciarSesion = useCallback(async (nombre, clave) => {
    const { access_token: token, expires_in: segundos } = await apiLogin(nombre.trim(), clave);
    sesionRef.current = { token, expiraEn: Date.now() + segundos * 1000, usuario: nombre.trim().toLowerCase() };
    try {
      const me = await obtenerSesion();
      sesionRef.current.usuario = me.nombre_usuario;
    } catch (error) {
      sesionRef.current = null;
      throw error;
    }
    guardarSesion(sesionRef.current);
    setUsuario(sesionRef.current.usuario);
    setAviso(null);
    setEstado("autenticado");
  }, []);

  const valor = useMemo(
    () => ({ estado, usuario, aviso, iniciarSesion, cerrarSesion }),
    [estado, usuario, aviso, iniciarSesion, cerrarSesion],
  );
  return <AuthContext.Provider value={valor}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const contexto = useContext(AuthContext);
  if (!contexto) throw new Error("useAuth debe usarse dentro de <AuthProvider>");
  return contexto;
}
