import { pathToFileURL } from "node:url";
import path from "node:path";
import bcrypt from "bcryptjs";
import { connectDatabase, disconnectDatabase } from "./db.js";
import { AuthSessionModel } from "./models/AuthSession.js";
import { UserModel } from "./models/User.js";

// Releases before this one created this account, with a password that is public in the repository history.
const RETIRED_DEFAULT_ADMIN_EMAIL = "admin@hanoi-city.local";

async function warnAboutRetiredAdmin(): Promise<void> {
  if (await UserModel.exists({ email: RETIRED_DEFAULT_ADMIN_EMAIL, role: "admin" })) {
    console.warn(
      `SECURITY: the old built-in administrator ${RETIRED_DEFAULT_ADMIN_EMAIL} still exists. ` +
        "Delete it, or make sure its password is no longer the built-in one.",
    );
  }
}

export async function ensureAdminAccount(
  options: { required?: boolean } = {},
): Promise<void> {
  const email = process.env.ADMIN_EMAIL?.trim().toLowerCase() ?? "";
  const password = process.env.ADMIN_PASSWORD ?? "";
  const name = process.env.ADMIN_NAME?.trim() || "System administrator";
  const username =
    process.env.ADMIN_USERNAME?.trim().toLowerCase() || "admin";
  if (!/^[a-z0-9][a-z0-9_.-]{1,31}$/.test(username)) {
    throw new Error(
      "ADMIN_USERNAME must be 2-32 chars: lowercase letters, digits, dot, underscore or dash.",
    );
  }

  if (email !== RETIRED_DEFAULT_ADMIN_EMAIL) await warnAboutRetiredAdmin();

  if (!email && !password) {
    if (options.required) {
      throw new Error(
        "Set ADMIN_EMAIL and ADMIN_PASSWORD before seeding the admin account.",
      );
    }
    return;
  }

  if (!email || !password || password.length < 10 || password.length > 128) {
    throw new Error(
      "Set ADMIN_EMAIL and an ADMIN_PASSWORD of 10 to 128 characters to seed the admin account.",
    );
  }

  const holder = await UserModel.findOne({ username });
  if (holder && holder.email !== email) {
    throw new Error(
      `The username "${username}" already belongs to ${holder.email}. ` +
        "Delete or rename that account, set ADMIN_EMAIL to its address to take it over, " +
        "or choose another ADMIN_USERNAME.",
    );
  }

  const existing = await UserModel.findOne({ email }).select("+passwordHash");
  if (existing) {
    const passwordMatches = await bcrypt.compare(
      password,
      existing.passwordHash,
    );
    if (
      existing.role !== "admin" ||
      existing.username !== username ||
      !passwordMatches
    ) {
      existing.role = "admin";
      existing.username = username;
      if (!passwordMatches) {
        existing.passwordHash = await bcrypt.hash(password, 12);
      }
      await existing.save();
      // A new password signs out every session opened with the old one.
      if (!passwordMatches) await AuthSessionModel.deleteMany({ userId: existing._id });
    }
    console.log(`Administrator role confirmed for ${email} (username: ${username}).`);
  } else {
    await UserModel.create({
      name,
      email,
      username,
      passwordHash: await bcrypt.hash(password, 12),
      role: "admin",
    });
    console.log(`Administrator account created for ${email} (username: ${username}).`);
  }
}

const invokedDirectly =
  process.argv[1] &&
  import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href;

if (invokedDirectly) {
  await connectDatabase();
  try {
    await ensureAdminAccount({ required: true });
  } finally {
    await disconnectDatabase();
  }
}
