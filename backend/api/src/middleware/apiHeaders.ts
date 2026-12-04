import type { RequestHandler } from "express";

/**
 * JSON API responses carry user-scoped data or session state, so browsers and
 * intermediary caches must not store them. The terrain STL is the one static,
 * cacheable exception (it is served with its own Cache-Control header).
 */
export const apiNoStore: RequestHandler = (req, res, next) => {
  if (!req.originalUrl.startsWith("/api/v1/assets/")) {
    res.setHeader("Cache-Control", "no-store");
    res.setHeader("Pragma", "no-cache");
  }
  next();
};
