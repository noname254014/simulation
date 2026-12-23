/**
 * Provider abstraction of the "advanced mode".  A provider turns a prompt into text; it knows nothing about the city.
 * Everything that comes back is UNTRUSTED text (RUL-47/48): the bridge parses it into a strict directive, `directive.ts` validates it, and the UI
 * asks the human before anything but a short-lived, shielded hint is applied.
 */
export interface AiRequest {
  system: string;
  user: string;
  maxTokens: number;
  temperature: number;
  /** structured snapshot, used only by the local heuristic provider (remote providers see it inside `user`) */
  context?: unknown;
}

export interface AiResponse {
  text: string;
  provider: string;
  model: string;
  ms: number;
  /** false for the rule-based local provider: it is NOT a language model and the UI must say so */
  isLLM: boolean;
}

export interface AiProvider {
  readonly id: string;
  readonly label: string;
  readonly isLLM: boolean;
  call(req: AiRequest, signal?: AbortSignal): Promise<AiResponse>;
}

export class AiError extends Error {
  readonly status: number | undefined;
  constructor(message: string, status?: number) {
    super(message);
    this.status = status;
  }
}

/** Never echo credentials: strip anything that looks like a key / bearer token from error text. */
export function redact(s: string): string {
  return s.replace(/(sk-[A-Za-z0-9_-]{6,}|Bearer\s+[A-Za-z0-9._-]{8,}|x-api-key[:=]\s*\S+)/gi, "[redacted]").slice(0, 600);
}

export async function postJson(url: string, headers: Record<string, string>, body: unknown, signal?: AbortSignal): Promise<unknown> {
  let res: Response;
  try {
    res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json", ...headers }, body: JSON.stringify(body), signal });
  } catch (e) {
    throw new AiError(redact(`network error: ${(e as Error).message}`));
  }
  const raw = await res.text();
  if (!res.ok) throw new AiError(redact(`HTTP ${res.status}: ${raw.slice(0, 300)}`), res.status);
  try {
    return JSON.parse(raw);
  } catch {
    throw new AiError("the provider did not return JSON");
  }
}
