import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe } from "vitest-axe";
import { describe, expect, it } from "vitest";
import { conSesion, existenciasEjemplo, fallar, mockApi, renderizarApp, rutasNormales, sinRed } from "../test/helpers.jsx";

const tarjetaDe = (producto) => screen.getByRole("heading", { name: producto }).closest("section");

describe("Existencias", () => {
  it("muestra totales y el saldo de cada producto por ubicación, sin problemas de accesibilidad", async () => {
    conSesion();
    mockApi(rutasNormales());
    const { container } = renderizarApp("/existencias");
    await screen.findByRole("heading", { name: "Primera" });

    const totales = screen.getAllByRole("definition").slice(0, 3).map((d) => d.textContent);
    expect(totales).toEqual(["65", "45", "110"]);

    const primera = within(tarjetaDe("Primera"));
    expect(primera.getByText("Bodega").nextSibling).toHaveTextContent("40");
    expect(primera.getByText("Camión").nextSibling).toHaveTextContent("30");
    expect(primera.getByText("Total").nextSibling).toHaveTextContent("70");
    expect(screen.getByText(/^Actualizado a las/)).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it("un saldo negativo se marca con texto y aviso, no solo con color", async () => {
    conSesion();
    mockApi(rutasNormales({
      "GET /api/v1/inventario/existencias": existenciasEjemplo({
        items: [{ producto_id: 3, producto: "Primera", activo: true, total: 40, por_ubicacion: [
          { ubicacion_id: 1, ubicacion: "Bodega", bolsas: 50 }, { ubicacion_id: 2, ubicacion: "Camión", bolsas: -10 }] }],
        totales_por_ubicacion: [{ ubicacion_id: 1, ubicacion: "Bodega", bolsas: 50 }, { ubicacion_id: 2, ubicacion: "Camión", bolsas: -10 }],
        total_general: 40,
      }),
    }));
    renderizarApp("/existencias");
    await screen.findByRole("heading", { name: "Primera" });
    expect(within(tarjetaDe("Primera")).getByText(/negativo/)).toBeInTheDocument();
    expect(screen.getByText("Hay saldos negativos")).toBeInTheDocument();
  });

  it("marca los productos inactivos que aún tienen saldo", async () => {
    conSesion();
    mockApi(rutasNormales({
      "GET /api/v1/inventario/existencias": existenciasEjemplo({
        items: [{ producto_id: 9, producto: "Pica", activo: false, total: 5, por_ubicacion: [
          { ubicacion_id: 1, ubicacion: "Bodega", bolsas: 5 }, { ubicacion_id: 2, ubicacion: "Camión", bolsas: 0 }] }],
      }),
    }));
    renderizarApp("/existencias");
    await screen.findByRole("heading", { name: "Pica" });
    expect(within(tarjetaDe("Pica")).getByText("Inactivo")).toBeInTheDocument();
  });

  it("muestra un estado vacío si no hay productos", async () => {
    conSesion();
    mockApi(rutasNormales({ "GET /api/v1/inventario/existencias": existenciasEjemplo({ items: [], total_general: 0, totales_por_ubicacion: [] }) }));
    renderizarApp("/existencias");
    expect(await screen.findByText("Todavía no hay productos")).toBeInTheDocument();
  });

  it("si falla la carga, explica qué pasó y permite reintentar", async () => {
    conSesion();
    let intentos = 0;
    mockApi(rutasNormales({
      "GET /api/v1/inventario/existencias": () => (++intentos === 1 ? sinRed()() : new Response(JSON.stringify(existenciasEjemplo()), { status: 200 })),
    }));
    const usuario = userEvent.setup();
    renderizarApp("/existencias");
    expect(await screen.findByRole("alert")).toHaveTextContent(/No se pudo conectar con el servidor/);
    await usuario.click(screen.getByRole("button", { name: "Reintentar" }));
    expect(await screen.findByRole("heading", { name: "Primera" })).toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("Actualizar vuelve a pedir los datos y conserva lo que ya se veía si falla", async () => {
    conSesion();
    let intentos = 0;
    const fetchSim = mockApi(rutasNormales({
      "GET /api/v1/inventario/existencias": () => (++intentos === 1
        ? new Response(JSON.stringify(existenciasEjemplo()), { status: 200 })
        : fallar(500, "internal_error", "Ocurrió un error interno.")()),
    }));
    const usuario = userEvent.setup();
    renderizarApp("/existencias");
    await screen.findByRole("heading", { name: "Primera" });
    await usuario.click(screen.getByRole("button", { name: "Actualizar existencias" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/Lo que ves puede estar desactualizado/);
    expect(screen.getByRole("heading", { name: "Primera" })).toBeInTheDocument(); // los datos no desaparecieron
    expect(fetchSim.llamadas.filter((l) => l.clave === "GET /api/v1/inventario/existencias")).toHaveLength(2);
  });
});
