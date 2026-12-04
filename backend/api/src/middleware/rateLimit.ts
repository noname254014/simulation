import rateLimit from "express-rate-limit";
import { HttpError } from "../lib/errors.js";

interface ProblemRateLimiterOptions {
  windowMs: number;
  limit: number;
  code: string;
  message: string;
}

/**
 * Rate limiters share the same problem+json error shape as the rest of the
 * API. express-rate-limit still sets the standard RateLimit-* headers and
 * Retry-After on rejection.
 */
export function createProblemRateLimiter(options: ProblemRateLimiterOptions) {
  return rateLimit({
    windowMs: options.windowMs,
    limit: options.limit,
    standardHeaders: true,
    legacyHeaders: false,
    handler: (_req, _res, next) => {
      next(new HttpError(429, options.code, options.message));
    },
  });
}
