import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";
import { createReadStream, cpSync, existsSync, statSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const apiPort = process.env.API_PORT ?? "4000";
const webPort = Number(process.env.VITE_PORT ?? 5173);

// Serve node_modules/cesium/Build/Cesium at /cesium (dev middleware + copy on build)
const here = path.dirname(fileURLToPath(import.meta.url));
const cesiumCandidates = [
  path.resolve(here, "../../node_modules/cesium/Build/Cesium"),
  path.resolve(here, "node_modules/cesium/Build/Cesium"),
];
const cesiumRoot = cesiumCandidates.find((p) => existsSync(p));

const MIME: Record<string, string> = {
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json",
  ".wasm": "application/wasm",
  ".png": "image/png",
  ".svg": "image/svg+xml",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".gif": "image/gif",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
  ".ttf": "font/ttf",
};

function cesiumStatic(): Plugin {
  return {
    name: "hcos-cesium-static",
    configureServer(server) {
      if (!cesiumRoot) return;
      server.middlewares.use("/cesium", (req, res, next) => {
        const rel = decodeURIComponent((req.url ?? "/").split("?")[0] ?? "/");
        const file = path.join(cesiumRoot, path.normalize(rel).replace(/^([/\\])+/, ""));
        if (!file.startsWith(cesiumRoot) || !existsSync(file) || !statSync(file).isFile()) {
          next();
          return;
        }
        res.setHeader(
          "Content-Type",
          MIME[path.extname(file).toLowerCase()] ?? "application/octet-stream",
        );
        res.setHeader("Cache-Control", "public, max-age=3600");
        createReadStream(file).pipe(res);
      });
    },
    closeBundle() {
      if (cesiumRoot) {
        cpSync(cesiumRoot, path.resolve("dist/cesium"), { recursive: true });
      }
    },
  };
}

export default defineConfig({
  plugins: [react(), cesiumStatic()],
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
