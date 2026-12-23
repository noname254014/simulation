/**
 * Anthropic Messages API provider.  Calling it straight from a browser needs the header `anthropic-dangerous-direct-browser-access: true`
 * and puts the key in the page: acceptable for a personal local run, NOT for a deployed site - use the proxy provider there
 * (`scripts/ai-proxy.mjs` keeps the key on the server).
 */
import { AiError, postJson, type AiProvider, type AiRequest, type AiResponse } from "./provider";

export interface AnthropicOptions {
  apiKey: string;
  model: string;
  baseUrl?: string; // default https://api.anthropic.com
  label?: string;
}

export class AnthropicProvider implements AiProvider {
  readonly id = "anthropic";
  readonly label: string;
  readonly isLLM = true;
  private readonly o: AnthropicOptions;
  constructor(o: AnthropicOptions) {
    this.o = o;
    this.label = o.label ?? `Anthropic (${o.model})`;
  }

  async call(req: AiRequest, signal?: AbortSignal): Promise<AiResponse> {
    const t0 = Date.now();
    const j = (await postJson(
      `${(this.o.baseUrl ?? "https://api.anthropic.com").replace(/\/+$/, "")}/v1/messages`,
      { "x-api-key": this.o.apiKey, "anthropic-version": "2023-06-01", "anthropic-dangerous-direct-browser-access": "true" },
      { model: this.o.model, max_tokens: req.maxTokens, temperature: req.temperature, system: req.system, messages: [{ role: "user", content: req.user }] },
      signal,
    )) as { content?: { type?: string; text?: string }[] };
    const text = (j.content ?? []).filter((c) => c.type === "text" && typeof c.text === "string").map((c) => c.text).join("\n");
    if (!text) throw new AiError("empty completion");
    return { text, provider: this.id, model: this.o.model, ms: Date.now() - t0, isLLM: true };
  }
}
