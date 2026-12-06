import { useEffect, useRef, useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";
import { Logo } from "../components/icons.jsx";
import Button from "../components/ui/Button.jsx";
import Field from "../components/ui/Field.jsx";
import { Alert } from "../components/ui/Feedback.jsx";
import { useTitulo } from "../hooks/useTitulo.js";

const MENSAJES = {
  invalid_credentials: "Usuario o contraseña incorrectos.",
  too_many_attempts: null, // el backend ya dice cuántos minutos esperar
};

export default function Login() {
  useTitulo("Iniciar sesión");
  const { estado, aviso, iniciarSesion } = useAuth();
  const navegar = useNavigate();
  const ubicacion = useLocation();
  const [usuario, setUsuario] = useState("");
  const [clave, setClave] = useState("");
  const [verClave, setVerClave] = useState(false);
  const [errores, setErrores] = useState({});
  const [errorGeneral, setErrorGeneral] = useState(null);
  const [enviando, setEnviando] = useState(false);
  const campoUsuario = useRef(null);
  const campoClave = useRef(null);

  useEffect(() => {
    campoUsuario.current?.focus();
  }, []);

  if (estado === "autenticado") return <Navigate to={ubicacion.state?.desde ?? "/"} replace />;

  async function alEnviar(evento) {
    evento.preventDefault();
    if (enviando) return;
    const nuevos = {};
    if (!usuario.trim()) nuevos.usuario = "Escribe tu usuario.";
    if (!clave) nuevos.clave = "Escribe tu contraseña.";
    setErrores(nuevos);
    setErrorGeneral(null);
    if (nuevos.usuario) return campoUsuario.current?.focus();
    if (nuevos.clave) return campoClave.current?.focus();

    setEnviando(true);
    try {
      await iniciarSesion(usuario, clave);
      navegar(ubicacion.state?.desde ?? "/", { replace: true });
    } catch (error) {
      setErrorGeneral(MENSAJES[error.code] ?? error.message);
      setClave(""); // una clave rechazada no se deja escrita
      campoClave.current?.focus();
      setEnviando(false);
    }
  }

  return (
    <main className="login" id="contenido">
      <div className="login__caja">
        <div className="login__marca">
          <Logo tamano={56} />
          <h1>Fuente de Oro</h1>
          <p>Sistema de inventarios</p>
        </div>
        <form onSubmit={alEnviar} noValidate>
          {aviso && !errorGeneral && <Alert tono="aviso">{aviso}</Alert>}
          {errorGeneral && <Alert tono="error">{errorGeneral}</Alert>}
          <Field
            ref={campoUsuario}
            etiqueta="Usuario"
            name="usuario"
            autoComplete="username"
            autoCapitalize="none"
            spellCheck={false}
            value={usuario}
            onChange={(e) => setUsuario(e.target.value)}
            error={errores.usuario}
          />
          <Field
            ref={campoClave}
            etiqueta="Contraseña"
            name="clave"
            type={verClave ? "text" : "password"}
            autoComplete="current-password"
            value={clave}
            onChange={(e) => setClave(e.target.value)}
            error={errores.clave}
            accion={
              <button type="button" className="btn btn--fantasma btn--compacto" onClick={() => setVerClave((v) => !v)} aria-pressed={verClave}>
                {verClave ? "Ocultar" : "Mostrar"}
              </button>
            }
          />
          <Button type="submit" cargando={enviando} className="btn--ancho">
            {enviando ? "Entrando…" : "Entrar"}
          </Button>
        </form>
      </div>
    </main>
  );
}
