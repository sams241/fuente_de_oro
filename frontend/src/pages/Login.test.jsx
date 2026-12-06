import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe } from "vitest-axe";
import { describe, expect, it } from "vitest";
import { fallar, mockApi, renderizarApp, rutasNormales, sinRed } from "../test/helpers.jsx";

const tokenOk = { access_token: "tok", token_type: "bearer", expires_in: 43200 };

async function abrirLogin() {
  const usuario = userEvent.setup();
  renderizarApp("/login");
  await screen.findByRole("heading", { name: "Fuente de Oro" });
  return usuario;
}

describe("Login", () => {
  it("tiene un foco inicial en el usuario y no incumple reglas de accesibilidad", async () => {
    mockApi({});
    const { container } = renderizarApp("/login");
    const campo = await screen.findByLabelText("Usuario");
    expect(campo).toHaveFocus();
    expect(await axe(container)).toHaveNoViolations();
  });

  it("valida campos vacíos sin llamar al servidor y enfoca el primero con error", async () => {
    const fetchSim = mockApi({});
    const usuario = await abrirLogin();
    await usuario.click(screen.getByRole("button", { name: "Entrar" }));
    expect(screen.getByText("Escribe tu usuario.")).toBeInTheDocument();
    expect(screen.getByLabelText("Usuario")).toHaveFocus();
    expect(screen.getByLabelText("Usuario")).toHaveAttribute("aria-invalid", "true");
    expect(fetchSim).not.toHaveBeenCalled();

    await usuario.type(screen.getByLabelText("Usuario"), "admin");
    await usuario.click(screen.getByRole("button", { name: "Entrar" }));
    expect(screen.getByText("Escribe tu contraseña.")).toBeInTheDocument();
    expect(screen.getByLabelText("Contraseña")).toHaveFocus();
  });

  it("con credenciales correctas entra y muestra el inicio", async () => {
    mockApi(rutasNormales({ "POST /api/v1/auth/login": tokenOk }));
    const usuario = await abrirLogin();
    await usuario.type(screen.getByLabelText("Usuario"), "  Admin ");
    await usuario.type(screen.getByLabelText("Contraseña"), "una-clave-segura");
    await usuario.click(screen.getByRole("button", { name: "Entrar" }));
    expect(await screen.findByRole("heading", { name: "Hola, admin" })).toBeInTheDocument();
    expect(JSON.parse(localStorage.getItem("fuente-de-oro.sesion")).token).toBe("tok");
  });

  it("con credenciales incorrectas muestra el error, vacía la contraseña y la enfoca", async () => {
    mockApi({ "POST /api/v1/auth/login": fallar(401, "invalid_credentials", "Usuario o contraseña incorrectos.") });
    const usuario = await abrirLogin();
    await usuario.type(screen.getByLabelText("Usuario"), "admin");
    await usuario.type(screen.getByLabelText("Contraseña"), "mala-clave");
    await usuario.click(screen.getByRole("button", { name: "Entrar" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Usuario o contraseña incorrectos.");
    expect(screen.getByLabelText("Contraseña")).toHaveValue("");
    expect(screen.getByLabelText("Contraseña")).toHaveFocus();
    expect(screen.getByLabelText("Usuario")).toHaveValue("admin"); // el usuario se conserva
    expect(localStorage.getItem("fuente-de-oro.sesion")).toBeNull();
  });

  it("muestra el mensaje del servidor cuando hay demasiados intentos", async () => {
    mockApi({ "POST /api/v1/auth/login": fallar(429, "too_many_attempts", "Demasiados intentos fallidos. Inténtalo de nuevo en 15 minuto(s).") });
    const usuario = await abrirLogin();
    await usuario.type(screen.getByLabelText("Usuario"), "admin");
    await usuario.type(screen.getByLabelText("Contraseña"), "x");
    await usuario.click(screen.getByRole("button", { name: "Entrar" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("15 minuto(s)");
  });

  it("si no hay conexión lo dice con claridad", async () => {
    mockApi({ "POST /api/v1/auth/login": sinRed() });
    const usuario = await abrirLogin();
    await usuario.type(screen.getByLabelText("Usuario"), "admin");
    await usuario.type(screen.getByLabelText("Contraseña"), "x");
    await usuario.click(screen.getByRole("button", { name: "Entrar" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/conectar con el servidor/i);
  });

  it("mientras entra, el botón se bloquea (un doble toque no envía dos veces)", async () => {
    let liberar;
    const fetchSim = mockApi(rutasNormales({
      "POST /api/v1/auth/login": () => new Promise((ok) => { liberar = () => ok(new Response(JSON.stringify(tokenOk), { status: 200 })); }),
    }));
    const usuario = await abrirLogin();
    await usuario.type(screen.getByLabelText("Usuario"), "admin");
    await usuario.type(screen.getByLabelText("Contraseña"), "clave");
    await usuario.click(screen.getByRole("button", { name: "Entrar" }));
    const boton = await screen.findByRole("button", { name: /Entrando/ });
    expect(boton).toBeDisabled();
    await usuario.dblClick(boton);
    expect(fetchSim.llamadas.filter((l) => l.clave === "POST /api/v1/auth/login")).toHaveLength(1);
    liberar();
    // Se espera a que termine DENTRO de esta prueba: una petición pendiente no debe contaminar la siguiente.
    expect(await screen.findByRole("heading", { name: "Hola, admin" })).toBeInTheDocument();
  });

  it("el botón Mostrar/Ocultar cambia la visibilidad de la contraseña", async () => {
    mockApi({});
    const usuario = await abrirLogin();
    const campo = screen.getByLabelText("Contraseña");
    expect(campo).toHaveAttribute("type", "password");
    await usuario.click(screen.getByRole("button", { name: "Mostrar" }));
    expect(campo).toHaveAttribute("type", "text");
    expect(screen.getByRole("button", { name: "Ocultar" })).toHaveAttribute("aria-pressed", "true");
  });

  it("después de iniciar sesión regresa a la pantalla que se quería abrir", async () => {
    mockApi(rutasNormales({ "POST /api/v1/auth/login": tokenOk }));
    const usuario = userEvent.setup();
    renderizarApp("/existencias"); // sin sesión: lo manda al login recordando a dónde iba
    await screen.findByLabelText("Usuario");
    await usuario.type(screen.getByLabelText("Usuario"), "admin");
    await usuario.type(screen.getByLabelText("Contraseña"), "clave");
    await usuario.click(screen.getByRole("button", { name: "Entrar" }));
    expect(await screen.findByRole("heading", { name: "Existencias" })).toBeInTheDocument();
    await waitFor(() => expect(document.title).toBe("Existencias · Fuente de Oro"));
  });
});
