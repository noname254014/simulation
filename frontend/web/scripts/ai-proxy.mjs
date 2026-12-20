#!/usr/bin/env node
/**
 * Local key-holding proxy for the "advanced mode" of the Hanoi live city.
 *
 *   AI_API_KEY=sk-... AI_KIND=openai    AI_MODEL=gpt-4o-mini           node scripts/ai-proxy.mjs
 *   AI_API_KEY=sk-... AI_KIND=anthropic AI_MODEL=claude-sonnet-5-5     node scripts/ai-proxy.mjs
 *   AI_KIND=openai AI_UPSTREAM_URL=http://127.0.0.1:11434/v1 AI_MODEL=llama3 AI_ALLOW_NO_KEY=1 node scripts/ai-proxy.mjs   (local Ollama)
 *
 * The browser POSTs {system, user, maxTokens, temperature} to http://127.0.0.1:8787/chat and receives {text, model}.  The API key stays in this
 * process' environment, is never returned, never logged.  Safeguards: binds to 127.0.0.1, CORS allow-list, 64 KB body limit, 20 requests / minute / IP,
 * 60 s upstream timeout, only the fields above are forwarded.
 */
import { createServer } from "node:http";

const env = process.env;
const KIND = env.AI_KIND === "anthropic" ? "anthropic" : "openai";
const BASE = (env.AI_UPSTREAM_URL || (KIND === "anthropic" ? "https://api.anthropic.com" : "https://api.openai.com/v1")).replace(/\/+$/, "");
const MODEL = env.AI_MODEL || (KIND === "anthropic" ? "claude-sonnet-5-5" : "gpt-4o-mini");
const KEY = env.AI_API_KEY || "";
const PORT = Number(env.PORT || 8787);
const HOST = env.HOST || "127.0.0.1";
const ORIGINS = (env.ALLOW_ORIGIN || "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5199,http://127.0.0.1:5199,http://localhost:4173,http://127.0.0.1:4173").split(",").map((s) => s.trim());
const RATE = Number(env.AI_RATE_PER_MIN || 20);
const MAX_BODY = 64 * 1024;

if (!KEY && env.AI_ALLOW_NO_KEY !== "1") {
  console.error("AI_API_KEY is not set (set AI_ALLOW_NO_KEY=1 for an upstream that needs no key, e.g. a local Ollama).");
  process.exit(2);
}

const hits = new Map();
function limited(ip) {
  const now = Date.now();
  const arr = (hits.get(ip) || []).filter((t) => now - t < 60000);
  arr.push(now);
  hits.set(ip, arr);
  return arr.length > RATE;
}

function send(res, status, body, origin) {
  const headers = { "Content-Type": "application/json", "Cache-Control": "no-store" };
  if (origin && ORIGINS.includes(origin)) {
    headers["Access-Control-Allow-Origin"] = origin;
    headers["Vary"] = "Origin";
  }
  res.writeHead(status, headers);
  res.end(JSON.stringify(body));
}

async function upstream(req) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 60000);
  try {
    if (KIND === "anthropic") {
      const r = await fetch(`${BASE}/v1/messages`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "x-api-key": KEY, "anthropic-version": "2023-06-01" },
        body: JSON.stringify({ model: MODEL, max_tokens: req.maxTokens, temperature: req.temperature, system: req.system, messages: [{ role: "user", content: req.user }] }),
        signal: ctl.signal,
      });
      const j = await r.json().catch(() => ({}));
      if (!r.ok) throw Object.assign(new Error(`upstream ${r.status}`), { status: r.status });
      return (j.content || []).filter((c) => c.type === "text").map((c) => c.text).join("\n");
    }
    const headers = { "Content-Type": "application/json" };
    if (KEY) headers.Authorization = `Bearer ${KEY}`;
    const r = await fetch(`${BASE}/chat/completions`, {
      method: "POST",
      headers,
      body: JSON.stringify({ model: MODEL, temperature: req.temperature, max_tokens: req.maxTokens, messages: [{ role: "system", content: req.system }, { role: "user", content: req.user }] }),
      signal: ctl.signal,
    });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw Object.assign(new Error(`upstream ${r.status}`), { status: r.status });
    return j.choices?.[0]?.message?.content ?? "";
  } finally {
    clearTimeout(timer);
  }
}

const server = createServer(async (rq, rs) => {
  const origin = rq.headers.origin;
  if (rq.method === "OPTIONS") {
    const h = { "Access-Control-Allow-Methods": "POST, GET, OPTIONS", "Access-Control-Allow-Headers": "Content-Type", "Access-Control-Max-Age": "600" };
    if (origin && ORIGINS.includes(origin)) {
      h["Access-Control-Allow-Origin"] = origin;
      h["Vary"] = "Origin";
    }
    rs.writeHead(204, h);
    return rs.end();
  }
  if (rq.method === "GET" && rq.url === "/health") return send(rs, 200, { ok: true, kind: KIND, model: MODEL, hasKey: Boolean(KEY) }, origin);
  if (rq.method !== "POST" || rq.url !== "/chat") return send(rs, 404, { error: "not found" }, origin);
  if (origin && !ORIGINS.includes(origin)) return send(rs, 403, { error: "origin not allowed" }, origin);
  const ip = rq.socket.remoteAddress || "?";
  if (limited(ip)) return send(rs, 429, { error: "rate limit" }, origin);
  let size = 0;
  const chunks = [];
  for await (const c of rq) {
    size += c.length;
    if (size > MAX_BODY) return send(rs, 413, { error: "body too large" }, origin);
    chunks.push(c);
  }
  let body;
  try {
    body = JSON.parse(Buffer.concat(chunks).toString("utf8"));
  } catch {
    return send(rs, 400, { error: "invalid json" }, origin);
  }
  const ok = typeof body.system === "string" && typeof body.user === "string" && body.system.length < 20000 && body.user.length < 40000;
  if (!ok) return send(rs, 400, { error: "expected {system, user}" }, origin);
  const req = {
    system: body.system,
    user: body.user,
    maxTokens: Math.min(2000, Math.max(16, Number(body.maxTokens) || 1000)),
    temperature: Math.min(1, Math.max(0, Number.isFinite(Number(body.temperature)) ? Number(body.temperature) : 0.2)),
  };
  try {
    const text = await upstream(req);
    if (!text) return send(rs, 502, { error: "empty completion" }, origin);
    return send(rs, 200, { text, model: MODEL }, origin);
  } catch (e) {
    const st = e && typeof e === "object" && "status" in e && Number(e.status) >= 400 ? 502 : 504;
    return send(rs, st, { error: "upstream failure" }, origin); // no upstream detail: it may echo request headers
  }
});

server.listen(PORT, HOST, () => console.log(`ai-proxy (${KIND}, model ${MODEL}) listening on http://${HOST}:${PORT}  key ${KEY ? "set" : "NOT set"}`));
