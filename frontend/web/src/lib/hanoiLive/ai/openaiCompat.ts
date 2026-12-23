/** OpenAI-compatible chat-completions provider (OpenAI, Azure-style gateways, OpenRouter, vLLM, Ollama, LM Studio, …). */
import { AiError, postJson, type AiProvider, type AiRequest, type AiResponse } from "./provider";

export interface OpenAiCompatOptions {
  baseUrl: string; // e.g. https://api.openai.com/v1  or  http://127.0.0.1:11434/v1
  apiKey?: string;
  model: string;
  label?: string;
}

export class OpenAiCompatProvider implements AiProvider {
  readonly id = "openai-compatible";
  readonly label: string;
  readonly isLLM = true;
  private readonly o: OpenAiCompatOptions;
  constructor(o: OpenAiCompatOptions) {
    this.o = o;
    this.label = o.label ?? `OpenAI-tương thích (${o.model})`;
  }

  async call(req: AiRequest, signal?: AbortSignal): Promise<AiResponse> {
    const t0 = Date.now();
    const headers: Record<string, string> = {};
    if (this.o.apiKey) headers.Authorization = `Bearer ${this.o.apiKey}`;
    const j = (await postJson(
      `${this.o.baseUrl.replace(/\/+$/, "")}/chat/completions`,
      headers,
      { model: this.o.model, temperature: req.temperature, max_tokens: req.maxTokens, messages: [{ role: "system", content: req.system }, { role: "user", content: req.user }] },
      signal,
    )) as { choices?: { message?: { content?: unknown } }[] };
    const text = j.choices?.[0]?.message?.content;
    if (typeof text !== "string" || !text.length) throw new AiError("empty completion");
    return { text, provider: this.id, model: this.o.model, ms: Date.now() - t0, isLLM: true };
  }
}
