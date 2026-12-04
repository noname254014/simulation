import type { RequestHandler } from "express";
import { isAllowedOrigin } from "./csrf.js";

/**
 * Exact-allowlist CORS for the local SPA. The Vite dev server normally proxies
 * /api and /ws, so these headers mainly support direct-origin development and
 * preflight requests; a disallowed origin simply receives no CORS grant.
 */
export const corsAllowlist: RequestHandler = (req, res, next) => {
  const origin = req.get("origin");
  if (origin && isAllowedOrigin(origin)) {
    res.setHeader("Access-Control-Allow-Origin", origin);
    res.setHeader("Vary", "Origin");
    res.setHeader("Access-Control-Allow-Credentials", "true");
    res.setHeader(
      "Access-Control-Allow-Methods",
      "GET,POST,PUT,PATCH,DELETE,OPTIONS",
    );
    res.setHeader(
      "Access-Control-Allow-Headers",
      "Content-Type,X-Request-Id,X-CSRF-Token",
    );
    res.setHeader("Access-Control-Max-Age", "600");
  }
  if (req.method === "OPTIONS") {
    res.status(204).end();
    return;
  }
  next();
};
