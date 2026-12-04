import bcrypt from "bcryptjs";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { connectDatabase, disconnectDatabase } from "./db.js";
import { UserModel } from "./models/User.js";

// Load the repo-root .env (the same file scripts/dev*.mjs use) so ADMIN_*
// work when this script runs standalone via `npm run db:seed-admin`.
// Existing process env vars take precedence over .env values.
const envCandidates = [
  path.resolve(process.cwd(), ".env"),
  path.resolve(process.cwd(), "..", "..", ".env"),
  path.resolve(
    path.dirname(fileURLToPath(import.meta.url)),
    "..",
    "..",
    "..",
    ".env",
  ),
];
for (const candidate of envCandidates) {
  if (existsSync(candidate)) {
    process.loadEnvFile(candidate);
    break;
  }
}

const email = process.env.ADMIN_EMAIL?.trim().toLowerCase();
const password = process.env.ADMIN_PASSWORD;
const name = process.env.ADMIN_NAME?.trim() || "System administrator";

if (!email || !password || password.length < 10 || password.length > 128) {
  throw new Error(
    "Set ADMIN_EMAIL and an ADMIN_PASSWORD of 10 to 128 characters before seeding.",
  );
}

await connectDatabase();
try {
  const existing = await UserModel.findOne({ email });
  if (existing) {
    existing.role = "admin";
    await existing.save();
    console.log(`Administrator role confirmed for ${email}.`);
  } else {
    await UserModel.create({
      name,
      email,
      passwordHash: await bcrypt.hash(password, 12),
      role: "admin",
    });
    console.log(`Administrator account created for ${email}.`);
  }
} finally {
  await disconnectDatabase();
}
