import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe } from "vitest-axe";
import { describe, expect, it } from "vitest";
import { conSesion, fallar, mockApi, paginaDe, producto, proveedor, renderizarApp, rutasNormales, sinRed, tienda } from "../../test/helpers.jsx";

const CASOS = [
  { ruta: "productos", titulo: "Productos", crear: producto, resumen: "Plátano de primera", nuevo: "Nuevo", vacio: "Todavía no hay productos" },
  { ruta: "proveedores", titulo: "Proveedores", crear: proveedor, resumen: "320 123 4567 · Vereda La Esperanza", nuevo: "Nuevo", vacio: "Todavía no hay proveedores" },
  { ruta: "tiendas", titulo: "Tiendas", crear: tienda, resumen: "Doña Marta · 601 555 1234 · Calle 1 # 2-3", nuevo: "Nueva", vacio: "Todavía no hay tiendas" },
];
const base = (ruta) => `/api/v1/${ruta}`;
const ultimaLlamada = (sim, ruta) => sim.llamadas.filter((l) => l.clave === `GET ${base(ruta)}`).at(-1);
const parametros = (llamada) => Object.fromEntries(llamada.url.searchParams);

describe("Hub de catálogos", () => {
  it("lista los tres catálogos y marca la sección en la navegación", async () => {
    conSesion();
    mockApi(rutasNormales());
    renderizarApp("/catalogos");
    expect(await screen.findByRole("heading", { name: "Catálogos" })).toBeInTheDocument();
    const enlaces = CASOS.map((c) => screen.getByRole("link", { name: new RegExp(c.titulo) }));
    expect(enlaces.map((e) => e.getAttribute("href"))).toEqual(CASOS.map((c) => `/catalogos/${c.ruta}`));
    expect(within(screen.getByRole("navigation", { name: "Principal" })).getByRole("link", { name: "Catálogos" })).toHaveAttribute("aria-current", "page");
  });

  it("la sección Catálogos sigue marcada dentro de sus pantallas", async () => {
    conSesion();
    mockApi(rutasNormales({ "GET /api/v1/productos": paginaDe([producto()]) }));
    renderizarApp("/catalogos/productos");
    await screen.findByText("Primera");
    expect(within(screen.getByRole("navigation", { name: "Principal" })).getByRole("link", { name: "Catálogos" })).toHaveAttribute("aria-current", "page");
  });
});

describe.each(CASOS)("Lista de $titulo", ({ ruta, titulo, crear, resumen, nuevo, vacio }) => {
  const abrir = (cambios = {}, ruta2 = `/catalogos/${ruta}`, opciones) => {
    conSesion();
    const sim = mockApi(rutasNormales({ [`GET ${base(ruta)}`]: paginaDe([crear({ id: 1, nombre: "Alfa" }), crear({ id: 2, nombre: "Beta", activo: false })]), ...cambios }));
    renderizarApp(ruta2, opciones);
    return sim;
  };

  it("muestra las filas con su resumen y enlaces al detalle, sin problemas de accesibilidad", async () => {
    const sim = abrir();
    expect(await screen.findByText("Alfa")).toBeInTheDocument();
    expect(screen.getAllByText(resumen)).toHaveLength(2);
    expect(screen.getByRole("link", { name: /Alfa/ })).toHaveAttribute("href", `/catalogos/${ruta}/1`);
    expect(screen.getByText("2 resultados")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: new RegExp(nuevo) })).toHaveAttribute("href", `/catalogos/${ruta}/nuevo`);
    expect(within(screen.getByRole("main")).getByRole("link", { name: /Catálogos/ })).toHaveAttribute("href", "/catalogos"); // volver
    expect(await axe(document.body)).toHaveNoViolations();
    expect(parametros(ultimaLlamada(sim, ruta))).toEqual({ activo: "true", limit: "20", offset: "0" }); // por defecto, solo activos
  });

  it("marca con texto los inactivos", async () => {
    abrir();
    const fila = (await screen.findByRole("link", { name: /Beta/ }));
    expect(within(fila).getByText("Inactivo")).toBeInTheDocument();
    expect(within(screen.getByRole("link", { name: /Alfa/ })).queryByText("Inactivo")).not.toBeInTheDocument();
  });

  it("el filtro Inactivos y Todos cambian lo que se pide al servidor", async () => {
    const sim = abrir();
    const usuario = userEvent.setup();
    await screen.findByText("Alfa");
    await usuario.click(screen.getByRole("radio", { name: "Inactivos" }));
    await screen.findByText("2 resultados");
    expect(parametros(ultimaLlamada(sim, ruta)).activo).toBe("false");
    await usuario.click(screen.getByRole("radio", { name: "Todos" }));
    await screen.findByText("2 resultados");
    expect(parametros(ultimaLlamada(sim, ruta))).not.toHaveProperty("activo");
    expect(screen.getByRole("radio", { name: "Todos" })).toBeChecked();
  });

  it("la búsqueda espera a que dejes de escribir y pide una sola vez", async () => {
    const sim = abrir();
    const usuario = userEvent.setup();
    await screen.findByText("Alfa");
    const antes = sim.llamadas.length;
    await usuario.type(screen.getByRole("searchbox"), "alf");
    await screen.findByText("2 resultados");
    await new Promise((r) => setTimeout(r, 500));
    const nuevas = sim.llamadas.slice(antes).filter((l) => l.clave === `GET ${base(ruta)}`);
    expect(nuevas.map((l) => l.url.searchParams.get("q"))).toEqual(["alf"]); // ni "a" ni "al"
  });

  it("si no hay datos explica cómo empezar; si los filtros no encuentran nada, lo dice", async () => {
    abrir({ [`GET ${base(ruta)}`]: paginaDe([]) });
    const usuario = userEvent.setup();
    expect(await screen.findByText(vacio)).toBeInTheDocument();
    await usuario.click(screen.getByRole("radio", { name: "Inactivos" }));
    expect(await screen.findByText("No se encontró nada con esos filtros")).toBeInTheDocument();
  });

  it("si falla la carga ofrece reintentar", async () => {
    let intentos = 0;
    abrir({ [`GET ${base(ruta)}`]: () => (++intentos === 1 ? sinRed()() : new Response(JSON.stringify(paginaDe([crear({ nombre: "Alfa" })])), { status: 200 })) });
    const usuario = userEvent.setup();
    expect(await screen.findByRole("alert")).toHaveTextContent(/No se pudo conectar/);
    await usuario.click(screen.getByRole("button", { name: "Reintentar" }));
    expect(await screen.findByText("Alfa")).toBeInTheDocument();
  });

  it("muestra, una sola vez, el aviso que dejó el formulario", async () => {
    abrir({}, { pathname: `/catalogos/${ruta}`, state: { aviso: "Cosa creada." } });
    expect(await screen.findByText("Cosa creada.")).toBeInTheDocument();
  });
});

describe("Paginación con «Ver más»", () => {
  const items = (desde, n) => Array.from({ length: n }, (_, i) => producto({ id: desde + i, nombre: `Producto ${desde + i}`, descripcion: null }));
  const servidor = () => ({
    "GET /api/v1/productos": ({ url }) => {
      const offset = Number(url.searchParams.get("offset"));
      return paginaDe(items(offset + 1, Math.min(20, 45 - offset)), 45);
    },
  });

  it("carga de 20 en 20 hasta el final y el botón desaparece", async () => {
    conSesion();
    mockApi(rutasNormales(servidor()));
    const usuario = userEvent.setup();
    renderizarApp("/catalogos/productos");
    await screen.findByText("Producto 20");
    expect(screen.queryByText("Producto 21")).not.toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: "Ver más (25 restantes)" }));
    await screen.findByText("Producto 40");
    await usuario.click(screen.getByRole("button", { name: "Ver más (5 restantes)" }));
    await screen.findByText("Producto 45");
    expect(screen.queryByRole("button", { name: /Ver más/ })).not.toBeInTheDocument();
    expect(screen.getAllByRole("link", { name: /Producto \d+/ })).toHaveLength(45);
  });

  it("en modo estricto de React un clic en «Ver más» envía UNA sola petición (regresión)", async () => {
    conSesion();
    const sim = mockApi(rutasNormales(servidor()));
    const usuario = userEvent.setup();
    renderizarApp("/catalogos/productos", { estricto: true });
    await screen.findByText("Producto 20");
    await usuario.click(screen.getByRole("button", { name: /Ver más/ }));
    await screen.findByText("Producto 40");
    expect(sim.llamadas.filter((l) => l.url.searchParams.get("offset") === "20")).toHaveLength(1);
  });

  it("si falla «Ver más», avisa y conserva lo que ya se veía", async () => {
    conSesion();
    mockApi(rutasNormales({
      "GET /api/v1/productos": ({ url }) => (url.searchParams.get("offset") === "0" ? paginaDe(items(1, 20), 45) : fallar(500, "internal_error", "Ocurrió un error interno.")()),
    }));
    const usuario = userEvent.setup();
    renderizarApp("/catalogos/productos");
    await screen.findByText("Producto 20");
    await usuario.click(screen.getByRole("button", { name: /Ver más/ }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Ocurrió un error interno.");
    expect(screen.getByText("Producto 20")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Ver más/ })).toBeEnabled(); // se puede reintentar
  });
});
