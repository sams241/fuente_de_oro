import { describe, expect, it } from "vitest";
import {
  formatearBolsas, formatearDinero, formatearFecha, formatearFechaHora, formatearNumero, nombreDelMes, pluralizar,
} from "./format.js";

const sinEspaciosRaros = (t) => t.replace(/[\u00a0\u202f]/g, " ");

describe("formato", () => {
  it("dinero: pesos enteros sin decimales y centavos solo si existen", () => {
    expect(sinEspaciosRaros(formatearDinero(20000))).toBe("$ 20.000");
    expect(sinEspaciosRaros(formatearDinero(19999.99))).toBe("$ 19.999,99");
    expect(sinEspaciosRaros(formatearDinero(0))).toBe("$ 0");
    expect(sinEspaciosRaros(formatearDinero(1_234_567.5))).toBe("$ 1.234.567,5");
    expect(sinEspaciosRaros(formatearDinero(undefined))).toBe("$ 0");
  });

  it("números con puntos de miles y negativos", () => {
    expect(formatearNumero(1234567)).toBe("1.234.567");
    expect(formatearNumero(-10)).toMatch(/^[-−]10$/);
    expect(formatearNumero(null)).toBe("0");
  });

  it("bolsas en singular y plural", () => {
    expect(formatearBolsas(1)).toBe("1 bolsa");
    expect(formatearBolsas(0)).toBe("0 bolsas");
    expect(formatearBolsas(25)).toBe("25 bolsas");
    expect(pluralizar(-1, "a", "b")).toBe("a");
  });

  it("las fechas de negocio no se corren un día por la zona horaria", () => {
    for (const fecha of ["2026-12-04", "2026-01-01", "2026-12-31"]) {
      const dia = Number(fecha.slice(8));
      expect(formatearFecha(fecha)).toMatch(new RegExp(`^${dia}\\b`));
    }
    expect(formatearFecha("2026-12-04")).toContain("2026");
    expect(nombreDelMes("2026-12-04")).toBe("diciembre");
  });

  it("los instantes UTC se muestran en hora de Colombia (UTC-5)", () => {
    // 03:30 UTC del 4 de diciembre = 22:30 del 3 de diciembre en Colombia
    const texto = sinEspaciosRaros(formatearFechaHora("2026-12-04T03:30:00Z"));
    expect(texto).toMatch(/^3\b.*dic/); // día 3, no 4: se convirtió a hora de Colombia
    expect(texto).toMatch(/10:30/);
  });
});
