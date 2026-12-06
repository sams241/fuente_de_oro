import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  // El backend solo permite el origen http://localhost:5173 (CORS), por eso el puerto es fijo.
  server: { port: 5173, strictPort: true },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: "./src/test/setup.js",
    css: false,
    exclude: ["tests/contract/**", "node_modules/**"],
  },
});
