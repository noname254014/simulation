import type { RequestHandler } from "express";
import { HttpError } from "../lib/errors.js";

const allowedOrigins = new Set(
  (
    process.env.ALLOWED_ORIGINS ??
    "http://127.0.0.1:5173,http://localhost:5173"
  )
    .split(",")
    .map((origin) => origin.trim().replace(/\/$/, ""))
    .filter(Boolean),
);

/** Exact-origin check shared by HTTP CSRF middleware and the WebSocket upgrade. */
export function isAllowedOrigin(origin: string | undefined): boolean {
  if (!origin) return false;
  try {
    return allowedOrigins.has(new URL(origin).origin);
  } catch {
    return false;
  }
}

export const sameOrigin: RequestHandler = (req, _res, next) => {
  if (!["POST", "PUT", "PATCH", "DELETE"].includes(req.method)) {
    next();
    return;
  }

  const origin = req.get("origin");
  const referer = req.get("referer");
  let requestOrigin: string | undefined;

  try {
    requestOrigin = origin
      ? new URL(origin).origin
      : referer
        ? new URL(referer).origin
        : undefined;
  } catch {
    next(new HttpError(403, "CSRF_ORIGIN", "Request must originate from this application."));
    return;
  }

  if (!isAllowedOrigin(requestOrigin)) {
    next(new HttpError(403, "CSRF_ORIGIN", "Request must originate from this application."));
    return;
  }

  next();
};
