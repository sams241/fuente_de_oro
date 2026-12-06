import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe } from "vitest-axe";
import { describe, expect, it } from "vitest";
import { conSesion, existenciasEjemplo, fallar, mockApi, pedidoResumen, pedidosEjemplo, renderizarApp, rutasNormales, ventasEjemplo } from "../test/helpers.jsx";

const tarjeta = (titulo) => screen.getByRole("heading", { name: titulo }).closest("section");

describe("Inicio", () => {
  it("muestra el resumen de existencias, ventas del mes y pedidos abiertos", async () => {
    conSesion();
    mockApi(rutasNormales({
      "GET /api/v1/pedidos": pedidosEjemplo([
        pedidoResumen({ id: 1, tienda: "Tienda La Esquina", bolsas_pendientes: 15, bolsas_entregadas: 10, bolsas_solicitadas: 25 }),
        pedidoResumen({ id: 2, tienda: "Tienda El Centro", bolsas_pendientes: 0, bolsas_entregadas: 8, bolsas_solicitadas: 8 }),
      ], 7),
    }));
    const { container } = renderizarApp("/");
    await screen.findByText("Tienda La Esquina");

    const existencias = within(tarjeta("Existencias"));
    expect(existencias.getByText("Bodega").nextSibling).toHaveTextContent("65");
    expect(existencias.getByText("Camión").nextSibling).toHaveTextContent("45");
    expect(existencias.getByText("Total").nextSibling).toHaveTextContent("110");

    const ventas = within(tarjeta("Ventas de diciembre"));
    expect(ventas.getByText(/413\.000/)).toBeInTheDocument();
    expect(ventas.getByText("19 bolsas en 2 entregas")).toBeInTheDocument();

    const pedidos = within(tarjeta("Pedidos abiertos"));
    expect(pedidos.getByText("Faltan 15 bolsas")).toBeInTheDocument();
    expect(pedidos.getByText("10 de 25")).toBeInTheDocument();
    expect(pedidos.getByText("Completo: falta cerrarlo")).toBeInTheDocument(); // sugiere la acción siguiente
    expect(pedidos.getByText("Y 5 más.")).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it("si falla una tarjeta, las demás siguen funcionando y esa ofrece reintentar", async () => {
    conSesion();
    let intentos = 0;
    mockApi(rutasNormales({
      "GET /api/v1/reportes/ventas": () => (++intentos === 1 ? fallar(500, "internal_error", "Ocurrió un error interno.")() : new Response(JSON.stringify(ventasEjemplo()), { status: 200 })),
    }));
    const usuario = userEvent.setup();
    renderizarApp("/");
    expect(await screen.findByText("Ocurrió un error interno.")).toBeInTheDocument();
    expect(within(tarjeta("Existencias")).getByText("110")).toBeInTheDocument(); // la otra tarjeta, intacta
    await usuario.click(screen.getByRole("button", { name: "Reintentar" }));
    expect(await screen.findByText(/413\.000/)).toBeInTheDocument();
  });

  it("avisa cuántos saldos negativos hay y lleva a las existencias", async () => {
    conSesion();
    mockApi(rutasNormales({
      "GET /api/v1/inventario/saldos-negativos": [
        { producto_id: 3, producto: "Primera", ubicacion_id: 2, ubicacion: "Camión", bolsas: -10 },
        { producto_id: 4, producto: "Extra", ubicacion_id: 2, ubicacion: "Camión", bolsas: -2 },
      ],
    }));
    renderizarApp("/");
    expect(await screen.findByText("2 saldos negativos por corregir")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Ver existencias" })).toHaveAttribute("href", "/existencias");
  });

  it("no muestra aviso de saldos si no hay ninguno", async () => {
    conSesion();
    mockApi(rutasNormales());
    renderizarApp("/");
    await screen.findByText("110");
    expect(screen.queryByText(/por corregir/)).not.toBeInTheDocument();
  });

  it("explica los estados vacíos en lugar de dejar tarjetas en blanco", async () => {
    conSesion();
    mockApi(rutasNormales({ "GET /api/v1/reportes/ventas": ventasEjemplo({ entregas: 0, total_bolsas: 0, total_valor: 0 }) }));
    renderizarApp("/");
    expect(await screen.findByText("No hay pedidos abiertos")).toBeInTheDocument();
    expect(screen.getByText("Aún no hay ventas este mes")).toBeInTheDocument();
  });

  it("usa singular y plural correctos", async () => {
    conSesion();
    mockApi(rutasNormales({
      "GET /api/v1/pedidos": pedidosEjemplo([pedidoResumen({ bolsas_pendientes: 1, bolsas_entregadas: 4, bolsas_solicitadas: 5 })]),
      "GET /api/v1/reportes/ventas": ventasEjemplo({ entregas: 1, total_bolsas: 1, total_valor: 20000 }),
    }));
    renderizarApp("/");
    expect(await screen.findByText("Faltan 1 bolsa")).toBeInTheDocument();
    expect(screen.getByText("1 bolsa en 1 entrega")).toBeInTheDocument();
  });

  it("al pedir las ventas usa los valores por defecto del backend (mes actual)", async () => {
    conSesion();
    const fetchSim = mockApi(rutasNormales());
    renderizarApp("/");
    await screen.findByText(/413\.000/);
    const llamada = fetchSim.llamadas.find((l) => l.clave === "GET /api/v1/reportes/ventas");
    expect([...llamada.url.searchParams.keys()]).toEqual([]);
    const pedidos = fetchSim.llamadas.find((l) => l.clave === "GET /api/v1/pedidos");
    expect(Object.fromEntries(pedidos.url.searchParams)).toEqual({ estado: "ABIERTO", limit: "5" });
  });
});
