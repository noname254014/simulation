import { Router } from "express";
import mongoose from "mongoose";
import { HttpError } from "../lib/errors.js";
import { notFound } from "../middleware/errorHandler.js";
import { createAnalysisRouter } from "./analysisRoutes.js";
import adminRoutes from "./adminRoutes.js";
import authRoutes from "./authRoutes.js";
import { createDataRouter } from "./dataRoutes.js";
import { createScenarioRouter } from "./scenarioRoutes.js";
import { createSimulationRouter } from "./simulationRoutes.js";
import { simulatorClient, type SimulatorClient } from "../services/simulatorClient.js";
import { redisStatus } from "../lib/redis.js";

export function createApiRouter(engine: SimulatorClient = simulatorClient) {
  const router = Router();

  router.get("/health", async (_req, res) => {
    if (mongoose.connection.readyState !== 1 || !mongoose.connection.db) {
      throw new HttpError(503, "DATABASE_UNAVAILABLE", "MongoDB is not connected.");
    }
    await mongoose.connection.db.admin().ping();
    const simulator = await engine.health();
    res.status(200).json({
      status: "ok",
      service: "hanoi-city-os-api",
      database: "connected",
      simulator: simulator.status,
      redis: await redisStatus(),
    });
  });

  router.use("/auth", authRoutes);
  router.use("/", createDataRouter(engine));
  router.use("/scenarios", createScenarioRouter(engine));
  router.use("/simulations", createSimulationRouter(engine));
  router.use("/analysis", createAnalysisRouter(engine));
  router.use("/admin", adminRoutes);
  router.use(notFound);

  return router;
}
