import type { RequestHandler } from "express";
import { HttpError } from "../lib/errors.js";

const BODY_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);

/**
 * Requests that carry a body must declare application/json. Endpoints such as
 * replay/logout send no body and remain valid without a Content-Type header.
 */
export const requireJsonBody: RequestHandler = (req, _res, next) => {
  if (!BODY_METHODS.has(req.method)) {
    next();
    return;
  }
  const contentLength = Number(req.get("content-length") ?? "0");
  const hasBody = contentLength > 0 || Boolean(req.get("transfer-encoding"));
  if (!hasBody) {
    next();
    return;
  }
  const contentType = (req.get("content-type") ?? "").toLowerCase();
  if (!contentType.startsWith("application/json")) {
    next(
      new HttpError(
        415,
        "UNSUPPORTED_MEDIA_TYPE",
        "Content-Type must be application/json.",
      ),
    );
    return;
  }
  next();
};
