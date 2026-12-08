import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe } from "vitest-axe";
import { describe, expect, it } from "vitest";
import { conSesion, fallar, mockApi, paginaDe, producto, proveedor, renderizarApp, respuesta, rutasNormales, sinRed, tienda } from "../../test/helpers.jsx";

const base = (ruta) => `/api/v1/${ruta}`;
const cuerpoDe = (sim, clave) => JSON.parse(sim.llamadas.find((l) => l.clave === clave).init.body);
const llamadas = (sim, clave) => sim.llamadas.filter((l) => l.clave === clave);

const CASOS = [
  { ruta: "productos", crear: producto, nuevoTitulo: "Nuevo producto", editarTitulo: "Editar producto", campos: ["Nombre", "Descripción"], creado: "Producto creado.", opcional: "Descripción", valorOpcional: "Plátano de primera" },
  { ruta: "proveedores", crear: proveedor, nuevoTitulo: "Nuevo proveedor", editarTitulo: "Editar proveedor", campos: ["Nombre", "Teléfono", "Dirección"], creado: "Proveedor creado.", opcional: "Teléfono", valorOpcional: "320 123 4567" },
  { ruta: "tiendas", crear: tienda, nuevoTitulo: "Nueva tienda", editarTitulo: "Editar tienda", campos: ["Nombre", "Persona de contacto", "Teléfono", "Dirección"], creado: "Tienda creada.", opcional: "Teléfono", valorOpcional: "601 555 1234" },
];

describe.each(CASOS)("Crear ($ruta)", ({ ruta, nuevoTitulo, campos, creado }) => {
  const abrir = (cambios = {}) => {
    conSesion();
    const sim = mockApi(rutasNormales({ [`GET ${base(ruta)}`]: paginaDe([]), [`POST ${base(ruta)}`]: () => respuesta({ id: 9 }, { status: 201 }), ...cambios }));
    renderizarApp(`/catalogos/${ruta}/nuevo`);
    return sim;
  };

  it("muestra los campos con etiqueta, enfoca el primero y no tiene problemas de accesibilidad", async () => {
    abrir();
    expect(await screen.findByRole("heading", { name: nuevoTitulo })).toBeInTheDocument();
    for (const etiqueta of campos) expect(screen.getByLabelText(etiqueta)).toBeInTheDocument();
    expect(screen.getByLabelText("Nombre")).toHaveFocus();
    expect(screen.queryByRole("button", { name: "Desactivar" })).not.toBeInTheDocument(); // no aplica al crear
    expect(await axe(document.body)).toHaveNoViolations();
  });

  it("sin nombre no llama al servidor y enfoca el campo con error", async () => {
    const sim = abrir();
    const usuario = userEvent.setup();
    await screen.findByLabelText("Nombre");
    await usuario.click(screen.getByRole("button", { name: "Crear" }));
    expect(screen.getByText("Escribe el nombre.")).toBeInTheDocument();
    expect(screen.getByLabelText("Nombre")).toHaveFocus();
    expect(screen.getByLabelText("Nombre")).toHaveAttribute("aria-invalid", "true");
    expect(llamadas(sim, `POST ${base(ruta)}`)).toHaveLength(0);
  });

  it("el error desaparece al corregir el campo", async () => {
    abrir();
    const usuario = userEvent.setup();
    await usuario.click(await screen.findByRole("button", { name: "Crear" }));
    expect(screen.getByText("Escribe el nombre.")).toBeInTheDocument();
    await usuario.type(screen.getByLabelText("Nombre"), "A");
    expect(screen.queryByText("Escribe el nombre.")).not.toBeInTheDocument();
  });

  it("crea solo con los campos escritos y vuelve a la lista con el aviso", async () => {
    const sim = abrir();
    const usuario = userEvent.setup();
    await usuario.type(await screen.findByLabelText("Nombre"), "  Nuevo nombre  ");
    await usuario.click(screen.getByRole("button", { name: "Crear" }));
    expect(await screen.findByText(creado)).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(/Productos|Proveedores|Tiendas/); // ya está en la lista
    expect(cuerpoDe(sim, `POST ${base(ruta)}`)).toEqual({ nombre: "Nuevo nombre" });
  });

  it("un doble toque no crea dos registros", async () => {
    let liberar;
    const sim = abrir({ [`POST ${base(ruta)}`]: () => new Promise((ok) => { liberar = () => ok(respuesta({ id: 9 }, { status: 201 })); }) });
    const usuario = userEvent.setup();
    await usuario.type(await screen.findByLabelText("Nombre"), "Uno");
    const boton = screen.getByRole("button", { name: "Crear" });
    await usuario.click(boton);
    await waitFor(() => expect(boton).toBeDisabled());
    await usuario.dblClick(boton);
    await usuario.keyboard("{Enter}");
    liberar();
    await screen.findByText(creado);
    expect(llamadas(sim, `POST ${base(ruta)}`)).toHaveLength(1);
  });

  it("si el servidor falla, muestra el error y conserva lo escrito", async () => {
    abrir({ [`POST ${base(ruta)}`]: fallar(500, "internal_error", "Ocurrió un error interno.") });
    const usuario = userEvent.setup();
    await usuario.type(await screen.findByLabelText("Nombre"), "Conservar esto");
    await usuario.click(screen.getByRole("button", { name: "Crear" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Ocurrió un error interno.");
    expect(screen.getByLabelText("Nombre")).toHaveValue("Conservar esto");
    expect(screen.getByRole("button", { name: "Crear" })).toBeEnabled(); // se puede reintentar
  });

  it("sin conexión lo dice claramente y no pierde los datos", async () => {
    abrir({ [`POST ${base(ruta)}`]: sinRed() });
    const usuario = userEvent.setup();
    await usuario.type(await screen.findByLabelText("Nombre"), "Sin red");
    await usuario.click(screen.getByRole("button", { name: "Crear" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/No se pudo conectar con el servidor/);
    expect(screen.getByLabelText("Nombre")).toHaveValue("Sin red");
  });
});

describe("Validaciones específicas al crear", () => {
  it("producto: el nombre repetido (409) se muestra junto al campo y lo enfoca", async () => {
    conSesion();
    mockApi(rutasNormales({ "POST /api/v1/productos": fallar(409, "duplicate_name", "Ya existe un producto con ese nombre.") }));
    renderizarApp("/catalogos/productos/nuevo");
    const usuario = userEvent.setup();
    await usuario.type(await screen.findByLabelText("Nombre"), "Primera");
    await usuario.click(screen.getByRole("button", { name: "Crear" }));
    expect(await screen.findByText("Ya existe un producto con ese nombre.")).toBeInTheDocument();
    expect(screen.getByLabelText("Nombre")).toHaveFocus();
  });

  it("producto: máximo 50 caracteres en el nombre", async () => {
    conSesion();
    const sim = mockApi(rutasNormales());
    renderizarApp("/catalogos/productos/nuevo");
    const usuario = userEvent.setup();
    await usuario.type(await screen.findByLabelText("Nombre"), "x".repeat(51));
    await usuario.click(screen.getByRole("button", { name: "Crear" }));
    expect(screen.getByText("Máximo 50 caracteres (llevas 51).")).toBeInTheDocument();
    expect(llamadas(sim, "POST /api/v1/productos")).toHaveLength(0);
  });

  it("tienda: un teléfono inválido se detecta sin llamar al servidor, y uno válido se acepta", async () => {
    conSesion();
    const sim = mockApi(rutasNormales({ "GET /api/v1/tiendas": paginaDe([]), "POST /api/v1/tiendas": () => respuesta({ id: 1 }, { status: 201 }) }));
    renderizarApp("/catalogos/tiendas/nueva".replace("nueva", "nuevo"));
    const usuario = userEvent.setup();
    await usuario.type(await screen.findByLabelText("Nombre"), "Tienda X");
    await usuario.type(screen.getByLabelText("Teléfono"), "abc");
    await usuario.click(screen.getByRole("button", { name: "Crear" }));
    expect(screen.getByText(/solo puede tener números/)).toBeInTheDocument();
    expect(screen.getByLabelText("Teléfono")).toHaveFocus();
    expect(screen.getByLabelText("Teléfono")).toHaveAttribute("inputmode", "tel"); // teclado numérico en el celular
    await usuario.clear(screen.getByLabelText("Teléfono"));
    await usuario.type(screen.getByLabelText("Teléfono"), "320 123 4567");
    await usuario.type(screen.getByLabelText("Persona de contacto"), "Marta");
    await usuario.click(screen.getByRole("button", { name: "Crear" }));
    await screen.findByText("Tienda creada.");
    expect(cuerpoDe(sim, "POST /api/v1/tiendas")).toEqual({ nombre: "Tienda X", contacto: "Marta", telefono: "320 123 4567" });
  });

  it("si el servidor rechaza un campo (422), el mensaje aparece en ese campo sin el prefijo técnico", async () => {
    conSesion();
    mockApi(rutasNormales({
      "POST /api/v1/tiendas": fallar(422, "validation_error", "Los datos enviados no son válidos.", [
        { campo: "body.telefono", mensaje: "Value error, El teléfono debe tener entre 7 y 15 dígitos", tipo: "value_error" }]),
    }));
    renderizarApp("/catalogos/tiendas/nuevo");
    const usuario = userEvent.setup();
    await usuario.type(await screen.findByLabelText("Nombre"), "Tienda X");
    await usuario.type(screen.getByLabelText("Teléfono"), "1234567"); // pasa la validación local; el "servidor" la rechaza
    await usuario.click(screen.getByRole("button", { name: "Crear" }));
    expect(await screen.findByText("El teléfono debe tener entre 7 y 15 dígitos")).toBeInTheDocument();
    expect(screen.queryByText(/Value error/)).not.toBeInTheDocument();
    expect(screen.getByLabelText("Teléfono")).toHaveFocus();
  });
});

describe.each(CASOS)("Editar ($ruta)", ({ ruta, crear, editarTitulo, opcional, valorOpcional }) => {
  const item = (c = {}) => crear({ id: 7, nombre: "Alfa", ...c });
  const abrir = (cambios = {}, id = "7") => {
    conSesion();
    const sim = mockApi(rutasNormales({
      [`GET ${base(ruta)}`]: paginaDe([]), [`GET ${base(ruta)}/7`]: item(), [`PATCH ${base(ruta)}/7`]: item(), ...cambios,
    }));
    renderizarApp(`/catalogos/${ruta}/${id}`);
    return sim;
  };

  it("carga los valores actuales, muestra el título y no tiene problemas de accesibilidad", async () => {
    abrir();
    expect(await screen.findByRole("heading", { name: editarTitulo })).toBeInTheDocument();
    expect(screen.getByLabelText("Nombre")).toHaveValue("Alfa");
    expect(screen.getByLabelText(opcional)).toHaveValue(valorOpcional);
    expect(screen.getByRole("button", { name: "Desactivar" })).toBeInTheDocument();
    expect(await axe(document.body)).toHaveNoViolations();
  });

  it("guarda solo lo que cambió", async () => {
    const sim = abrir();
    const usuario = userEvent.setup();
    const nombre = await screen.findByLabelText("Nombre");
    await usuario.clear(nombre);
    await usuario.type(nombre, "Alfa 2");
    await usuario.click(screen.getByRole("button", { name: "Guardar cambios" }));
    expect(await screen.findByText("Cambios guardados.")).toBeInTheDocument();
    expect(cuerpoDe(sim, `PATCH ${base(ruta)}/7`)).toEqual({ nombre: "Alfa 2" });
  });

  it("vaciar un campo opcional lo borra (null)", async () => {
    const sim = abrir();
    const usuario = userEvent.setup();
    await usuario.clear(await screen.findByLabelText(opcional));
    await usuario.click(screen.getByRole("button", { name: "Guardar cambios" }));
    await screen.findByText("Cambios guardados.");
    expect(cuerpoDe(sim, `PATCH ${base(ruta)}/7`)).toEqual({ [{ Descripción: "descripcion", Teléfono: "telefono" }[opcional]]: null });
  });

  it("si no cambias nada, lo dice y no llama al servidor", async () => {
    const sim = abrir();
    const usuario = userEvent.setup();
    await usuario.click(await screen.findByRole("button", { name: "Guardar cambios" }));
    expect(screen.getByText("No hiciste ningún cambio.")).toBeInTheDocument();
    expect(llamadas(sim, `PATCH ${base(ruta)}/7`)).toHaveLength(0);
  });

  it("un id que no existe muestra un mensaje claro con salida", async () => {
    abrir({ [`GET ${base(ruta)}/999`]: fallar(404, "x_not_found", "No existe.") }, "999");
    expect(await screen.findByRole("alert")).toHaveTextContent(/no existe/i);
    expect(screen.getAllByRole("link", { name: /Productos|Proveedores|Tiendas/ })[0]).toBeInTheDocument();
  });

  it("un id que no es un número tampoco rompe la pantalla ni llama al servidor", async () => {
    const sim = abrir({}, "abc");
    expect(await screen.findByRole("alert")).toHaveTextContent(/no existe/i);
    expect(llamadas(sim, `GET ${base(ruta)}/abc`)).toHaveLength(0);
  });

  it("si falla la carga ofrece reintentar", async () => {
    let intentos = 0;
    abrir({ [`GET ${base(ruta)}/7`]: () => (++intentos === 1 ? sinRed()() : new Response(JSON.stringify(item()), { status: 200 })) });
    const usuario = userEvent.setup();
    await usuario.click(await screen.findByRole("button", { name: "Reintentar" }));
    expect(await screen.findByLabelText("Nombre")).toHaveValue("Alfa");
  });
});

describe("Desactivar y reactivar", () => {
  const abrir = (item, extra = {}) => {
    conSesion();
    const sim = mockApi(rutasNormales({
      "GET /api/v1/productos": paginaDe([]), "GET /api/v1/productos/7": item, "PATCH /api/v1/productos/7": { ...item, activo: !item.activo }, ...extra,
    }));
    renderizarApp("/catalogos/productos/7");
    return sim;
  };

  it("pide confirmación en la página, con el foco en Cancelar, y explica qué pasará", async () => {
    abrir(producto({ id: 7 }));
    const usuario = userEvent.setup();
    await usuario.click(await screen.findByRole("button", { name: "Desactivar" }));
    const dialogo = screen.getByRole("alertdialog", { name: /Desactivar «Primera»/ });
    expect(within(dialogo).getByText(/historial y sus existencias se conservan/)).toBeInTheDocument();
    expect(within(dialogo).getByRole("button", { name: "Cancelar" })).toHaveFocus();
    await usuario.click(within(dialogo).getByRole("button", { name: "Cancelar" }));
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Desactivar" })).toBeInTheDocument();
  });

  it("al confirmar envía solo {activo: false} y vuelve a la lista con el aviso", async () => {
    const sim = abrir(producto({ id: 7 }));
    const usuario = userEvent.setup();
    await usuario.click(await screen.findByRole("button", { name: "Desactivar" }));
    await usuario.click(screen.getByRole("button", { name: "Sí, desactivar" }));
    expect(await screen.findByText("Producto desactivado.")).toBeInTheDocument();
    expect(cuerpoDe(sim, "PATCH /api/v1/productos/7")).toEqual({ activo: false });
  });

  it("si hay cambios sin guardar, avisa que se descartarán", async () => {
    abrir(producto({ id: 7 }));
    const usuario = userEvent.setup();
    await usuario.type(await screen.findByLabelText("Nombre"), " editado");
    await usuario.click(screen.getByRole("button", { name: "Desactivar" }));
    expect(screen.getByRole("alertdialog")).toHaveTextContent(/cambios sin guardar/);
  });

  it("si falla al desactivar, lo dice y deja el formulario como estaba", async () => {
    abrir(producto({ id: 7 }), { "PATCH /api/v1/productos/7": fallar(500, "internal_error", "Ocurrió un error interno.") });
    const usuario = userEvent.setup();
    await usuario.click(await screen.findByRole("button", { name: "Desactivar" }));
    await usuario.click(screen.getByRole("button", { name: "Sí, desactivar" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Ocurrió un error interno.");
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Desactivar" })).toBeEnabled();
  });

  it("un registro inactivo se marca con texto y se puede reactivar sin confirmación", async () => {
    const sim = abrir(producto({ id: 7, activo: false }));
    const usuario = userEvent.setup();
    expect(await screen.findByText("Inactivo")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Desactivar" })).not.toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: "Reactivar" }));
    expect(await screen.findByText("Producto reactivado.")).toBeInTheDocument();
    expect(cuerpoDe(sim, "PATCH /api/v1/productos/7")).toEqual({ activo: true });
  });
});
