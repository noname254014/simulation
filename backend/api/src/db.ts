import mongoose from "mongoose";

mongoose.set("strictQuery", true);
mongoose.set("sanitizeFilter", true);

export const mongoUri =
  process.env.MONGODB_URI ??
  "mongodb://127.0.0.1:27017/hanoi_city_os_local";

export async function connectDatabase(): Promise<void> {
  await mongoose.connect(mongoUri, { serverSelectionTimeoutMS: 5000 });
}

export async function disconnectDatabase(): Promise<void> {
  await mongoose.disconnect();
}
