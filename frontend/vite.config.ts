import { fileURLToPath, URL } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) },
  },
  server: {
    port: 5173,
    // The browser always talks to its own origin; the dev server passes API calls on.
    proxy: {
      "/api": { target: process.env.API_PROXY_TARGET ?? "http://localhost:8000" },
    },
  },
  build: {
    // ECharts and KaTeX are large, but only loaded by the pages that need them.
    chunkSizeWarningLimit: 700,
  },
  test: {
    environment: "jsdom",
    setupFiles: "./src/test/setup.ts",
    css: false,
    restoreMocks: true,
  },
});
