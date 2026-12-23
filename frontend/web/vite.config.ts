import { resolve } from "node:path";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const apiPort = process.env.API_PORT ?? "4000";
const webPort = Number(process.env.VITE_PORT ?? 5173);

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      // main app + standalone Hanoi city viewer (city.html, no login)
      input: {
        main: resolve(import.meta.dirname, "index.html"),
        city: resolve(import.meta.dirname, "city.html"),
        live: resolve(import.meta.dirname, "live.html"),
      },
    },
  },
  server: {
    host: "127.0.0.1",
    port: webPort,
    strictPort: true,
    proxy: {
      "/api": {
        target: `http://127.0.0.1:${apiPort}`,
        changeOrigin: true,
      },
      "/ws": {
        target: `http://127.0.0.1:${apiPort}`,
        changeOrigin: true,
        ws: true,
      },
    },
  },
});
