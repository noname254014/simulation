import type { RequestHandler } from "express";
import { HttpError } from "../lib/errors.js";
import type { UserRole } from "../models/User.js";
import {
  authenticateSession,
  sessionTokenFromRequest,
} from "../services/authService.js";

export const requireAuth: RequestHandler = async (req, res, next) => {
  const user = await authenticateSession(sessionTokenFromRequest(req));
  if (!user) {
    throw new HttpError(401, "AUTH_REQUIRED", "Please sign in.");
  }
  res.locals.user = user;
  next();
};

export function requireRole(...roles: UserRole[]): RequestHandler {
  return (_req, res, next) => {
    const user = res.locals.user;
    if (!user) {
      next(new HttpError(401, "AUTH_REQUIRED", "Please sign in."));
      return;
    }
    if (!roles.includes(user.role)) {
      next(new HttpError(403, "FORBIDDEN", "Your role cannot perform this action."));
      return;
    }
    next();
  };
}
