import { pathToFileURL } from "node:url";
import path from "node:path";
import bcrypt from "bcryptjs";
import { connectDatabase, disconnectDatabase } from "./db.js";
import { UserModel } from "./models/User.js";

// Built-in admin used when ADMIN_EMAIL/ADMIN_PASSWORD are not configured,
// so a fresh deploy always has a working admin login (username "admin").
const FALLBACK_ADMIN = {
  email: "admin@hanoi-city.local",
  password: "20071423Huy!",
  name: "Administrator",
};

export async function ensureAdminAccount(
  options: { required?: boolean } = {},
): Promise<void> {
  const envEmail = process.env.ADMIN_EMAIL?.trim().toLowerCase();
  const envPassword = process.env.ADMIN_PASSWORD;
  const useFallback = !envEmail && !envPassword;

  const email = envEmail || (useFallback ? FALLBACK_ADMIN.email : "");
  const password = envPassword || (useFallback ? FALLBACK_ADMIN.password : "");
  const name =
    process.env.ADMIN_NAME?.trim() ||
    (useFallback ? FALLBACK_ADMIN.name : "System administrator");
  const username =
    process.env.ADMIN_USERNAME?.trim().toLowerCase() || "admin";
  if (!/^[a-z0-9][a-z0-9_.-]{1,31}$/.test(username)) {
    throw new Error(
      "ADMIN_USERNAME must be 2-32 chars: lowercase letters, digits, dot, underscore or dash.",
    );
  }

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
