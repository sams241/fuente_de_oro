import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { conSesion, fallar, mockApi, renderizarApp, rutasNormales, sinRed } from "./test/helpers.jsx";

describe("sesión y navegación", () => {
  it("sin sesión, cualquier pantalla lleva al login (y no consulta datos)", async () => {
    const fetchSim = mockApi({});
    renderizarApp("/existencias");
    expect(await screen.findByLabelText("Usuario")).toBeInTheDocument();
    expect(fetchSim).not.toHaveBeenCalled();
  });

  it("con una sesión guardada vigente, la comprueba con el servidor y abre el inicio", async () => {
    conSesion();
    const fetchSim = mockApi(rutasNormales());
    renderizarApp("/");
    expect(await screen.findByRole("heading", { name: "Hola, admin" })).toBeInTheDocument();
    const me = fetchSim.llamadas.find((l) => l.clave === "GET /api/v1/auth/me");
    expect(me.init.headers.Authorization).toBe("Bearer token-de-prueba");
  });

  it("si el servidor dice que la sesión venció, vuelve al login con un aviso", async () => {
    conSesion();
    mockApi({ "GET /api/v1/auth/me": fallar(401, "token_expired", "La sesión venció.") });
    renderizarApp("/");
    expect(await screen.findByLabelText("Usuario")).toBeInTheDocument();
    expect(screen.getByText("La sesión venció. Inicia sesión de nuevo.")).toBeInTheDocument();
    expect(localStorage.getItem("fuente-de-oro.sesion")).toBeNull();
  });

  it("si se vence a mitad de uso (otra llamada da 401), cierra la sesión con el aviso", async () => {
    conSesion();
    mockApi(rutasNormales({ "GET /api/v1/inventario/existencias": fallar(401, "token_expired", "Venció.") }));
    renderizarApp("/existencias");
    expect(await screen.findByLabelText("Usuario")).toBeInTheDocument();
    expect(screen.getByText("La sesión venció. Inicia sesión de nuevo.")).toBeInTheDocument();
  });

  it("si al abrir no hay conexión, confía en la sesión guardada en lugar de sacar al usuario", async () => {
    conSesion();
    mockApi(rutasNormales({ "GET /api/v1/auth/me": sinRed(), "GET /api/v1/inventario/existencias": sinRed() }));
    renderizarApp("/existencias");
    expect(await screen.findByRole("heading", { name: "Existencias" })).toBeInTheDocument();
    expect(await screen.findByText(/No se pudo conectar con el servidor/)).toBeInTheDocument();
    expect(screen.queryByLabelText("Usuario")).not.toBeInTheDocument();
  });

  it("una sesión guardada ya vencida se ignora sin llamar al servidor", async () => {
    conSesion({ expiraEn: Date.now() - 1000 });
    const fetchSim = mockApi({});
    renderizarApp("/");
    expect(await screen.findByLabelText("Usuario")).toBeInTheDocument();
    expect(fetchSim).not.toHaveBeenCalled();
  });

  it("Salir cierra la sesión y borra lo guardado", async () => {
    conSesion();
    mockApi(rutasNormales());
    const usuario = userEvent.setup();
    renderizarApp("/");
    await screen.findByRole("heading", { name: "Hola, admin" });
    await usuario.click(screen.getByRole("button", { name: "Salir" }));
    expect(await screen.findByLabelText("Usuario")).toBeInTheDocument();
    expect(localStorage.getItem("fuente-de-oro.sesion")).toBeNull();
  });

  it("la navegación marca la sección actual y permite cambiar de pantalla", async () => {
    conSesion();
    mockApi(rutasNormales());
    const usuario = userEvent.setup();
    renderizarApp("/");
    const nav = await screen.findByRole("navigation", { name: "Principal" });
    expect(within(nav).getByRole("link", { name: "Inicio" })).toHaveAttribute("aria-current", "page");
    await usuario.click(within(nav).getByRole("link", { name: "Existencias" }));
    expect(await screen.findByRole("heading", { name: "Existencias" })).toBeInTheDocument();
    expect(within(nav).getByRole("link", { name: "Existencias" })).toHaveAttribute("aria-current", "page");
    expect(within(nav).getByRole("link", { name: "Inicio" })).not.toHaveAttribute("aria-current");
  });

  it("una ruta que no existe muestra una página clara con salida", async () => {
    conSesion();
    mockApi(rutasNormales());
    renderizarApp("/no-existe");
    expect(await screen.findByRole("heading", { name: "Esta página no existe" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Ir al inicio" })).toHaveAttribute("href", "/");
  });

  it("incluye un enlace para saltar al contenido y avisa si se pierde la conexión", async () => {
    conSesion();
    mockApi(rutasNormales());
    renderizarApp("/");
    await screen.findByRole("heading", { name: "Hola, admin" });
    expect(screen.getByRole("link", { name: "Saltar al contenido" })).toHaveAttribute("href", "#contenido");
    window.dispatchEvent(new Event("offline"));
    expect(await screen.findByText(/Sin conexión a internet/)).toBeInTheDocument();
    window.dispatchEvent(new Event("online"));
    await waitFor(() => expect(screen.queryByText(/Sin conexión a internet/)).not.toBeInTheDocument());
  });
});
