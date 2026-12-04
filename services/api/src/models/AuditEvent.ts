import mongoose, { Schema, Types, type Model } from "mongoose";

export interface AuditEventFields {
  actorId: Types.ObjectId;
  action: string;
  resourceType: string;
  resourceId: Types.ObjectId;
}

const auditEventSchema = new Schema<AuditEventFields>(
  {
    actorId: {
      type: Schema.Types.ObjectId,
      ref: "User",
      required: true,
      index: true,
    },
    action: { type: String, required: true, maxlength: 80 },
    resourceType: { type: String, required: true, maxlength: 40 },
    resourceId: { type: Schema.Types.ObjectId, required: true },
  },
  { timestamps: true, strict: true },
);

auditEventSchema.index({ createdAt: -1 });

export const AuditEventModel: Model<AuditEventFields> =
  (mongoose.models.AuditEvent as Model<AuditEventFields> | undefined) ??
  mongoose.model<AuditEventFields>("AuditEvent", auditEventSchema);
