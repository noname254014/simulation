import { createHash, randomBytes } from "node:crypto";
import bcrypt from "bcryptjs";
import type { Request } from "express";
import mongoose, { Types } from "mongoose";
import { AuthSessionModel } from "../models/AuthSession.js";
import { toPublicUser, UserModel, type PublicUser } from "../models/User.js";
import { HttpError } from "../lib/errors.js";

export const SESSION_COOKIE = "hcos_session";
const SESSION_TTL_MS = 8 * 60 * 60 * 1000;
const SESSION_PATTERN = /^[A-Za-z0-9_-]{43}$/;
const PASSWORD_MIN_LENGTH = 10;

function hashToken(token: string): string {
  return createHash("sha256").update(token).digest("hex");
}

function bodyObject(value: unknown): Record<string, unknown> {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new HttpError(422, "VALIDATION_FAILED", "Request body must be an object.");
  }
  return value as Record<string, unknown>;
}

function validateCredentials(
  value: unknown,
  registering: boolean,
): { name?: string; email?: string; username?: string; password: string } {
  const body = bodyObject(value);
  const allowedFields = registering
    ? new Set(["name", "email", "password"])
    : new Set(["email", "password"]);

  if (Object.keys(body).some((key) => !allowedFields.has(key))) {
    throw new HttpError(
      422,
      "VALIDATION_FAILED",
      "Only the documented authentication fields are accepted.",
    );
  }

  const identifier =
    typeof body.email === "string" ? body.email.trim() : "";
  const password = typeof body.password === "string" ? body.password : "";

  if (registering) {
    const email = identifier.toLowerCase();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || email.length > 254) {
      throw new HttpError(422, "VALIDATION_FAILED", "Enter a valid email address.");
    }
    if (password.length < PASSWORD_MIN_LENGTH || password.length > 128) {
      throw new HttpError(
        422,
        "VALIDATION_FAILED",
        `Password must contain ${PASSWORD_MIN_LENGTH} to 128 characters.`,
      );
    }
    const name = typeof body.name === "string" ? body.name.trim() : "";
    if (name.length < 2 || name.length > 80) {
      throw new HttpError(422, "VALIDATION_FAILED", "Name must contain 2 to 80 characters.");
    }
    return { name, email, password };
  }

  if (password.length < PASSWORD_MIN_LENGTH || password.length > 128) {
    throw new HttpError(
      422,
      "VALIDATION_FAILED",
      `Password must contain ${PASSWORD_MIN_LENGTH} to 128 characters.`,
    );
  }

  if (identifier.includes("@")) {
    const email = identifier.toLowerCase();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || email.length > 254) {
      throw new HttpError(422, "VALIDATION_FAILED", "Enter a valid email address or username.");
    }
    return { email, password };
  }

  const username = identifier.toLowerCase();
  if (!/^[a-z0-9][a-z0-9_.-]{1,31}$/.test(username)) {
    throw new HttpError(422, "VALIDATION_FAILED", "Enter a valid email address or username.");
  }
  return { username, password };
}

async function createSession(userId: string): Promise<string> {
  const token = randomBytes(32).toString("base64url");
  await AuthSessionModel.create({
    userId: new Types.ObjectId(userId),
    tokenHash: hashToken(token),
    expiresAt: new Date(Date.now() + SESSION_TTL_MS),
  });
  return token;
}

export async function register(
  input: unknown,
): Promise<{ user: PublicUser; token: string }> {
  const credentials = validateCredentials(input, true);
  const passwordHash = await bcrypt.hash(credentials.password, 12);
  const user = await UserModel.create({
    name: credentials.name,
    email: credentials.email,
    passwordHash,
    role: "analyst",
  });
  return { user: toPublicUser(user), token: await createSession(user.id) };
}

export async function login(
  input: unknown,
): Promise<{ user: PublicUser; token: string }> {
  const credentials = validateCredentials(input, false);
  const filter = credentials.email
    ? { email: credentials.email }
    : { username: credentials.username, role: "admin" as const };
  const user = await UserModel.findOne(filter).select("+passwordHash");
  if (!user || !(await bcrypt.compare(credentials.password, user.passwordHash))) {
    throw new HttpError(401, "AUTH_INVALID_CREDENTIALS", "Email or password is incorrect.");
  }
  return { user: toPublicUser(user), token: await createSession(user.id) };
}

export async function authenticateSession(
  token: string | undefined,
): Promise<PublicUser | null> {
  if (!token || !SESSION_PATTERN.test(token)) return null;
  const session = await AuthSessionModel.findOne({
    tokenHash: hashToken(token),
    expiresAt: mongoose.trusted({ $gt: new Date() }),
  });
  if (!session) return null;
  const user = await UserModel.findById(session.userId);
  return user ? toPublicUser(user) : null;
}

export async function revokeSession(token: string | undefined): Promise<void> {
  if (token && SESSION_PATTERN.test(token)) {
    await AuthSessionModel.deleteOne({ tokenHash: hashToken(token) });
  }
}

export function sessionTokenFromRequest(request: Request): string | undefined {
  const token = request.cookies?.[SESSION_COOKIE];
  return typeof token === "string" ? token : undefined;
}

export const sessionCookieOptions = {
  httpOnly: true,
  sameSite: "strict" as const,
  secure: process.env.NODE_ENV === "production",
  path: "/",
  maxAge: SESSION_TTL_MS,
};
