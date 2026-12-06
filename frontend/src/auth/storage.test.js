import { afterEach, describe, expect, it, vi } from "vitest";
import { borrarSesion, guardarSesion, leerSesion } from "./storage.js";

afterEach(() => {
  vi.restoreAllMocks();
  localStorage.clear();
});

describe("almacenamiento de la sesión", () => {
  it("guarda y lee una sesión vigente", () => {
    guardarSesion({ token: "t", expiraEn: Date.now() + 1000, usuario: "admin" });
    expect(leerSesion()).toMatchObject({ token: "t", usuario: "admin" });
  });

  it("una sesión vencida se descarta y se borra", () => {
    guardarSesion({ token: "t", expiraEn: 1000, usuario: "admin" });
    expect(leerSesion(5000)).toBeNull();
    expect(localStorage.length).toBe(0);
  });

  it.each([["no es JSON", "{rota"], ["sin token", JSON.stringify({ expiraEn: Date.now() + 1000 })], ["expiraEn no numérico", JSON.stringify({ token: "t", expiraEn: "mañana" })]])(
    "ignora datos dañados (%s)", (_n, crudo) => {
      localStorage.setItem("fuente-de-oro.sesion", crudo);
      expect(leerSesion()).toBeNull();
    });

  it("no revienta si el navegador no deja usar el almacenamiento (modo privado)", () => {
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => { throw new Error("cuota"); });
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => { throw new Error("bloqueado"); });
    expect(() => guardarSesion({ token: "t", expiraEn: 1, usuario: "a" })).not.toThrow();
    expect(leerSesion()).toBeNull();
  });

  it("borrarSesion elimina lo guardado", () => {
    guardarSesion({ token: "t", expiraEn: Date.now() + 1000, usuario: "a" });
    borrarSesion();
    expect(leerSesion()).toBeNull();
  });
});
