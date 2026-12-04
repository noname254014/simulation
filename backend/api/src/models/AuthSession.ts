import mongoose, { Schema, Types, type Model } from "mongoose";

export interface AuthSessionFields {
  userId: Types.ObjectId;
  tokenHash: string;
  expiresAt: Date;
}

const authSessionSchema = new Schema<AuthSessionFields>(
  {
    userId: {
      type: Schema.Types.ObjectId,
      ref: "User",
      required: true,
      index: true,
    },
    tokenHash: { type: String, required: true, unique: true },
    expiresAt: { type: Date, required: true, expires: 0 },
  },
  { timestamps: true, strict: true },
);

export const AuthSessionModel: Model<AuthSessionFields> =
  (mongoose.models.AuthSession as Model<AuthSessionFields> | undefined) ??
  mongoose.model<AuthSessionFields>("AuthSession", authSessionSchema);
