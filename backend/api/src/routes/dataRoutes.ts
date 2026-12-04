import { Router } from "express";
import { requireAuth } from "../middleware/auth.js";
import { simulatorClient, type SimulatorClient } from "../services/simulatorClient.js";

export function createDataRouter(engine: SimulatorClient = simulatorClient) {
  const router = Router();

  router.get("/network", requireAuth, async (_req, res) => {
    res.status(200).json(await engine.get("/api/v1/network"));
  });
  router.get("/basin", requireAuth, async (_req, res) => {
    res.status(200).json(await engine.get("/api/v1/basin"));
  });
  router.get("/contracts", requireAuth, async (_req, res) => {
    res.status(200).json(await engine.get("/api/v1/contracts"));
  });

  return router;
}
