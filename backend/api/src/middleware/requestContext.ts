import { randomUUID } from "node:crypto";
import type { RequestHandler } from "express";

/**
 * Attach a correlation id to every API request and emit one structured
 * access-log line when the response finishes.
 *
 * The incoming X-Request-Id is trusted only when it matches a conservative
 * character/length pattern; otherwise a fresh UUID is generated. The chosen
 * id is echoed in the response header and included in problem+json bodies so
 * a browser error can be matched to a server log line.
 */

const REQUEST_ID_PATTERN = /^[A-Za-z0-9][A-Za-z0-9._:-]{7,127}$/;

export function requestIdFor(headerValue: string | undefined): string {
  return headerValue && REQUEST_ID_PATTERN.test(headerValue)
    ? headerValue
    : randomUUID();
}

export const requestContext: RequestHandler = (req, res, next) => {
  const requestId = requestIdFor(req.get("x-request-id"));
  res.locals.requestId = requestId;
  res.setHeader("X-Request-Id", requestId);

  if (process.env.HCOS_HTTP_LOG === "0") {
    next();
    return;
  }

  const startedAt = process.hrtime.bigint();
  res.on("finish", () => {
    const durationMs = Number(process.hrtime.bigint() - startedAt) / 1_000_000;
    const line = JSON.stringify({
      level: res.statusCode >= 500 ? "error" : "info",
      msg: "http_request",
      requestId,
      method: req.method,
      path: req.originalUrl.split("?")[0],
      status: res.statusCode,
      duration_ms: Math.round(durationMs * 10) / 10,
    });
    if (res.statusCode >= 500) console.error(line);
    else console.log(line);
  });

  next();
};
