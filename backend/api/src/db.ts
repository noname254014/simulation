import mongoose from "mongoose";

mongoose.set("strictQuery", true);
mongoose.set("sanitizeFilter", true);

const mongoUri =
  process.env.MONGODB_URI ??
  (process.env.NODE_ENV === "production"
    ? ""
    : "mongodb://127.0.0.1:27017/hanoi_city_os_local");

if (!mongoUri) {
  throw new Error("MONGODB_URI is required in production.");
}

/*
export const mongoUri =
  process.env.MONGODB_URI ??
  "mongodb://127.0.0.1:27017/hanoi_city_os_local";

export async function connectDatabase(): Promise<void> {
  await mongoose.connect(mongoUri, { serverSelectionTimeoutMS: 5000 });
}*/

export async function disconnectDatabase(): Promise<void> {
  await mongoose.disconnect();
}
