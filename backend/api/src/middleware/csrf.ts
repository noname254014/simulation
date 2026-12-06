import type { RequestHandler } from "express";
import { HttpError } from "../lib/errors.js";

const allowedOrigins = new Set(
  (
    process.env.ALLOWED_ORIGINS ??
    "http://127.0.0.1:5173,http://localhost:5173"
  )
    .split(",")
    .map((origin) => origin.trim())
    .filter(Boolean),
);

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

  const sameHost = (() => {
    if (!requestOrigin) return false;
    const host = req.get("host");
    if (!host) return false;
    try {
      return new URL(requestOrigin).host === host;
    } catch {
      return false;
    }
  })();

  if (!requestOrigin || (!sameHost && !allowedOrigins.has(requestOrigin))) {
    next(new HttpError(403, "CSRF_ORIGIN", "Request must originate from this application."));
    return;
  }

  next();
};
