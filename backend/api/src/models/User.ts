import mongoose from "mongoose";
import {
  HydratedDocument,
  Schema,
  Types,
  type Model,
} from "mongoose";

export type UserRole = "viewer" | "analyst" | "admin";

export interface UserFields {
  name: string;
  email: string;
  username?: string;
  passwordHash: string;
  role: UserRole;
  createdAt?: Date;
}

export type UserDocument = HydratedDocument<UserFields>;

const userSchema = new Schema<UserFields>(
  {
    name: { type: String, required: true, trim: true, maxlength: 80 },
    email: {
      type: String,
      required: true,
      lowercase: true,
      trim: true,
      unique: true,
      maxlength: 254,
    },
    username: {
      type: String,
      lowercase: true,
      trim: true,
      unique: true,
      sparse: true,
      maxlength: 32,
    },
    passwordHash: { type: String, required: true, select: false },
    role: {
      type: String,
      enum: ["viewer", "analyst", "admin"],
      default: "analyst",
      required: true,
    },
  },
  { timestamps: true, strict: true },
);

export const UserModel: Model<UserFields> =
  (mongoose.models.User as Model<UserFields> | undefined) ??
  mongoose.model<UserFields>("User", userSchema);

export interface PublicUser {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  createdAt: string;
}

export function toPublicUser(user: UserDocument): PublicUser {
  const createdAt = user.createdAt;
  if (!(createdAt instanceof Date)) {
    throw new Error("User timestamps are missing.");
  }
  return {
    id: (user._id as Types.ObjectId).toString(),
    name: user.name,
    email: user.email,
    role: user.role,
    createdAt: createdAt.toISOString(),
  };
}
