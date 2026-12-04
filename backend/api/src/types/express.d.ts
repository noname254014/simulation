import type { PublicUser } from "../services/authService.js";

declare global {
  namespace Express {
    interface Locals {
      user?: PublicUser;
    }
  }
}

export {};
