import { Router } from "express";
import { HttpError } from "../lib/errors.js";
import { requireAuth, requireRole } from "../middleware/auth.js";
import { AuditEventModel } from "../models/AuditEvent.js";
import { toPublicUser, UserModel, type UserRole } from "../models/User.js";
import { recordAudit } from "../services/auditService.js";

const roles = new Set<UserRole>(["viewer", "analyst", "admin"]);
const router = Router();

router.use(requireAuth, requireRole("admin"));

router.get("/users", async (_req, res) => {
  const users = await UserModel.find().sort({ createdAt: -1 }).limit(200);
  res.status(200).json({ users: users.map(toPublicUser) });
});

router.patch("/users/:id/role", async (req, res) => {
  const user = res.locals.user;
  if (!user) throw new HttpError(401, "AUTH_REQUIRED", "Please sign in.");
  const body = req.body;
  if (
    typeof body !== "object" ||
    body === null ||
    Array.isArray(body) ||
    Object.keys(body).length !== 1 ||
    typeof body.role !== "string" ||
    !roles.has(body.role as UserRole)
  ) {
    throw new HttpError(
      422,
      "VALIDATION_FAILED",
      "Supply one valid role: viewer, analyst, or admin.",
    );
  }
  const targetId = req.params.id;
  if (typeof targetId !== "string") {
    throw new HttpError(400, "INVALID_ID", "A valid user identifier is required.");
  }
  if (targetId === user.id) {
    throw new HttpError(409, "SELF_ROLE_CHANGE", "Administrators cannot change their own role.");
  }
  const target = await UserModel.findById(targetId);
  if (!target) throw new HttpError(404, "NOT_FOUND", "User not found.");
  const nextRole = body.role as UserRole;
  if (target.role === "admin" && nextRole !== "admin") {
    const adminCount = await UserModel.countDocuments({ role: "admin" });
    if (adminCount <= 1) {
      throw new HttpError(
        409,
        "LAST_ADMIN",
        "The last administrator cannot be demoted.",
      );
    }
  }

  target.role = nextRole;
  await target.save();
  await recordAudit(user.id, "user.role_changed", "User", target._id);
  res.status(200).json({ user: toPublicUser(target) });
});

router.get("/audit", async (_req, res) => {
  const events = await AuditEventModel.find()
    .sort({ createdAt: -1 })
    .limit(100)
    .populate("actorId", "name email role");
  res.status(200).json({ events });
});

export default router;
