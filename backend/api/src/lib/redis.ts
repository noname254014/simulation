import { Redis } from "ioredis";

/**
 * Optional Redis integration. Enabled only when REDIS_URL is set; every
 * helper degrades gracefully (returns null / false) when Redis is absent
 * or unreachable so the API keeps working on MongoDB alone.
 */

const REDIS_URL = process.env.REDIS_URL;
const EVENTS_CHANNEL = "hcos:run-events";

let client: Redis | null = null;
let subscriber: Redis | null = null;
let failed = false;

export function redisConfigured(): boolean {
  return typeof REDIS_URL === "string" && REDIS_URL.length > 0;
}

function lazyClient(): Redis | null {
  if (!redisConfigured() || failed) return null;
  if (!client) {
    client = new Redis(REDIS_URL as string, {
      lazyConnect: true,
      maxRetriesPerRequest: 1,
      connectTimeout: 3000,
      retryStrategy: (times: number) => (times > 3 ? null : Math.min(times * 200, 1000)),
    });
    client.on("error", () => {
      failed = true;
    });
    client.connect().catch(() => {
      failed = true;
    });
  }
  return client;
}

export function eventsChannel(): string {
  return EVENTS_CHANNEL;
}

/** Publish a JSON event; no-op when Redis is not configured/available. */
export async function publishRunEvent(payload: string): Promise<void> {
  const redis = lazyClient();
  if (!redis || redis.status !== "ready") return;
  try {
    await redis.publish(EVENTS_CHANNEL, payload);
  } catch {
    failed = true;
  }
}

/** Subscribe to run events from other API instances (Redis mode only). */
export async function subscribeRunEvents(
  handler: (payload: string) => void,
): Promise<() => void> {
  if (!redisConfigured() || failed) return () => {};
  if (!subscriber) {
    subscriber = new Redis(REDIS_URL as string, {
      lazyConnect: true,
      maxRetriesPerRequest: 1,
      connectTimeout: 3000,
    });
    subscriber.on("error", () => {
      failed = true;
    });
    await subscriber.connect().catch(() => {
      failed = true;
    });
    if (failed || subscriber.status !== "ready") return () => {};
    subscriber.on("message", (_channel, message) => handler(message));
    await subscriber.subscribe(EVENTS_CHANNEL);
  }
  return () => {
    void subscriber?.unsubscribe(EVENTS_CHANNEL);
  };
}

export async function redisStatus(): Promise<"disabled" | "ok" | "error"> {
  if (!redisConfigured()) return "disabled";
  const redis = lazyClient();
  if (!redis) return "error";
  try {
    const pong = await redis.ping();
    return pong === "PONG" ? "ok" : "error";
  } catch {
    return "error";
  }
}

export async function closeRedis(): Promise<void> {
  await client?.quit().catch(() => {});
  await subscriber?.quit().catch(() => {});
  client = null;
  subscriber = null;
}
