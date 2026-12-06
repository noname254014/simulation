import { Router } from "express";
import rateLimit from "express-rate-limit";
import { HttpError } from "../lib/errors.js";
import { requireAuth } from "../middleware/auth.js";
import {
  login,
  register,
  revokeSession,
  SESSION_COOKIE,
  sessionCookieOptions,
  sessionTokenFromRequest,
} from "../services/authService.js";

const router = Router();
const loginLimiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  limit: 10,
  standardHeaders: true,
  legacyHeaders: false,
  handler: (_req, _res, next) => {
    next(new HttpError(429, "AUTH_RATE_LIMITED", "Too many sign-in attempts. Try again later."));
  },
});

router.post("/register", loginLimiter, async (req, res) => {
  const session = await register(req.body);
  res.cookie(SESSION_COOKIE, session.token, sessionCookieOptions);
  res.status(201).json({ user: session.user });
});

router.post("/login", loginLimiter, async (req, res) => {
  const session = await login(req.body);
  res.cookie(SESSION_COOKIE, session.token, sessionCookieOptions);
  res.status(200).json({ user: session.user });
});

router.get("/me", requireAuth, (_req, res) => {
  res.status(200).json({ user: res.locals.user });
});

router.post("/logout", requireAuth, async (req, res) => {
  await revokeSession(sessionTokenFromRequest(req));
  res.clearCookie(SESSION_COOKIE, {
    ...sessionCookieOptions,
    maxAge: undefined,
  });
  res.status(204).end();
});

export default router;
