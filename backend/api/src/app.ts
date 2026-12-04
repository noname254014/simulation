import "./db.js";
import { existsSync } from "node:fs";
import path from "node:path";
import cookieParser from "cookie-parser";
import express from "express";
import helmet from "helmet";
import { errorHandler } from "./middleware/errorHandler.js";
import { sameOrigin } from "./middleware/csrf.js";
import { apiNoStore } from "./middleware/apiHeaders.js";
import { corsAllowlist } from "./middleware/cors.js";
import { requireJsonBody } from "./middleware/contentType.js";
import { createProblemRateLimiter } from "./middleware/rateLimit.js";
import { requestContext } from "./middleware/requestContext.js";
import { createApiRouter } from "./routes/apiRouter.js";
import { simulatorClient, type SimulatorClient } from "./services/simulatorClient.js";

export function createApp(engine: SimulatorClient = simulatorClient) {
  const app = express();
  app.disable("x-powered-by");
  app.use(helmet());
  app.use(express.json({ limit: "64kb", strict: true }));
  app.use(cookieParser());
  app.use(requestContext);
  const globalLimiter = createProblemRateLimiter({
    windowMs: 60 * 1000,
    limit: 300,
    code: "API_RATE_LIMITED",
    message: "Too many API requests. Try again later.",
  });
  app.use(
    "/api/v1",
    apiNoStore,
    corsAllowlist,
    sameOrigin,
    requireJsonBody,
    globalLimiter,
    createApiRouter(engine),
  );

  if (process.env.NODE_ENV === "production") {
    const webDist = path.resolve(
      process.env.WEB_DIST ?? path.join(process.cwd(), "frontend", "web", "dist"),
    );
    if (existsSync(webDist)) {
      app.use(express.static(webDist, { index: false, maxAge: "1h" }));
      app.get("/{*path}", (req, res, next) => {
        if (req.accepts("html")) {
          res.sendFile(path.join(webDist, "index.html"));
          return;
        }
        next();
      });
    }
  }

  app.use(errorHandler);
  return app;
}
