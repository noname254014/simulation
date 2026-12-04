import { Router } from "express";
import { Types } from "mongoose";
import { HttpError } from "../lib/errors.js";
import { requireAuth, requireRole } from "../middleware/auth.js";
import { AuditEventModel } from "../models/AuditEvent.js";
import { toPublicUser, UserModel, type UserRole } from "../models/User.js";
import { recordAudit } from "../services/auditService.js";

const roles = new Set<UserRole>(["viewer", "analyst", "admin"]);
const router = Router();

router.use(requireAuth, requireRole("admin"));

function queryLimit(value: unknown, fallback: number, maximum: number): number {
  if (value === undefined) return fallback;
  if (typeof value !== "string" || !/^\d+$/.test(value)) {
    throw new HttpError(
      400,
      "INVALID_QUERY",
      `limit must be an integer from 1 to ${maximum}.`,
    );
  }
  const parsed = Number(value);
  if (!Number.isInteger(parsed) || parsed < 1 || parsed > maximum) {
    throw new HttpError(
      400,
      "INVALID_QUERY",
      `limit must be an integer from 1 to ${maximum}.`,
    );
  }
  return parsed;
}

interface PopulatedActor {
  _id: Types.ObjectId;
  name: string;
  email: string;
  role: UserRole;
}

interface AuditRow {
  _id: Types.ObjectId;
  action: string;
  resourceType: string;
  resourceId: Types.ObjectId;
  actorId: PopulatedActor | Types.ObjectId | null;
  createdAt: Date;
}

function serializeAuditEvent(row: AuditRow) {
  const actor =
    row.actorId !== null &&
    typeof row.actorId === "object" &&
    "name" in row.actorId
      ? row.actorId
      : null;
  return {
    id: row._id.toString(),
    action: row.action,
    resourceType: row.resourceType,
    resourceId: row.resourceId.toString(),
    actor: actor
      ? {
          id: actor._id.toString(),
          name: actor.name,
          email: actor.email,
          role: actor.role,
        }
      : null,
    createdAt: row.createdAt.toISOString(),
  };
}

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

router.get("/audit", async (req, res) => {
  const limit = queryLimit(req.query.limit, 50, 200);
  const rawAction = req.query.action;
  if (
    rawAction !== undefined &&
    (typeof rawAction !== "string" || !/^[a-z0-9._-]{1,80}$/.test(rawAction))
  ) {
    throw new HttpError(
      400,
      "INVALID_QUERY",
      "action must be a lowercase audit action such as scenario.created.",
    );
  }
  const filter = rawAction ? { action: rawAction } : {};
  const [rows, count] = await Promise.all([
    AuditEventModel.find(filter)
      .sort({ createdAt: -1 })
      .limit(limit)
      .populate("actorId", "name email role")
      .lean(),
    AuditEventModel.countDocuments(filter),
  ]);
  res.status(200).json({
    events: (rows as unknown as AuditRow[]).map(serializeAuditEvent),
    count,
    limit,
  });
});

export default router;
