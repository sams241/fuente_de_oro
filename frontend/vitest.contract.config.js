// Pruebas de contrato: llaman al backend REAL para comprobar que las respuestas tienen la forma que la interfaz espera.
// Ver README ("Pruebas de contrato"). Variables: CONTRACT_API_URL, CONTRACT_USER, CONTRACT_PASSWORD.
import { defineConfig } from "vitest/config";

export default defineConfig({
  test: { environment: "node", include: ["tests/contract/**/*.test.js"], testTimeout: 20000 },
});
