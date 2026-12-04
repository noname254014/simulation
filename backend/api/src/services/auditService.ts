import { Types } from "mongoose";
import { AuditEventModel } from "../models/AuditEvent.js";

export async function recordAudit(
  actorId: string | Types.ObjectId,
  action: string,
  resourceType: string,
  resourceId: string | Types.ObjectId,
): Promise<void> {
  await AuditEventModel.create({
    actorId: typeof actorId === "string" ? new Types.ObjectId(actorId) : actorId,
    action,
    resourceType,
    resourceId:
      typeof resourceId === "string" ? new Types.ObjectId(resourceId) : resourceId,
  });
}
