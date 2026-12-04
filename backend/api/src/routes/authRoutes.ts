import { Router } from "express";
import { requireAuth } from "../middleware/auth.js";
import { createProblemRateLimiter } from "../middleware/rateLimit.js";
import {
  login,
  register,
  revokeSession,
  SESSION_COOKIE,
  sessionCookieOptions,
  sessionTokenFromRequest,
} from "../services/authService.js";

const router = Router();
const authLimiter = createProblemRateLimiter({
  windowMs: 15 * 60 * 1000,
  limit: 10,
  code: "AUTH_RATE_LIMITED",
  message: "Too many sign-in attempts. Try again later.",
});

router.post("/register", authLimiter, async (req, res) => {
  const session = await register(req.body);
  res.cookie(SESSION_COOKIE, session.token, sessionCookieOptions);
  res.status(201).json({ user: session.user });
});

router.post("/login", authLimiter, async (req, res) => {
  const session = await login(req.body);
  res.cookie(SESSION_COOKIE, session.token, sessionCookieOptions);
  res.status(200).json({ user: session.user });
});

router.get("/me", requireAuth, (_req, res) => {
  res.status(200).json({ user: res.locals.user });
});

/**
 * Logout is idempotent: an expired/absent session is not an error, and the
 * cookie is always cleared so a stale browser session cannot keep retrying.
 */
router.post("/logout", async (req, res) => {
  await revokeSession(sessionTokenFromRequest(req));
  res.clearCookie(SESSION_COOKIE, {
    ...sessionCookieOptions,
    maxAge: undefined,
  });
  res.status(204).end();
});

export default router;
