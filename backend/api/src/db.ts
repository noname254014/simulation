import mongoose from "mongoose";

mongoose.set("strictQuery", true);
mongoose.set("sanitizeFilter", true);

const MONGO_ENV_VARS = [
  "MONGODB_URI",
  "MONGO_URI",
  "MONGODB_URL",
  "MONGO_URL",
  "DATABASE_URL",
] as const;

const mongoUri =
  MONGO_ENV_VARS.map((name) => process.env[name]).find(
    (value): value is string => Boolean(value)
  ) ??
  (process.env.NODE_ENV === "production"
    ? ""
    : "mongodb://127.0.0.1:27017/hanoi_city_os_local");

if (!mongoUri) {
  throw new Error(
    `MongoDB connection string is required. Set one of: ${MONGO_ENV_VARS.join(", ")}.`
  );
}

export async function connectDatabase(): Promise<void> {
  await mongoose.connect(mongoUri, { serverSelectionTimeoutMS: 8000 });
}

export async function disconnectDatabase(): Promise<void> {
  await mongoose.disconnect();
}
