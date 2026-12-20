/** Provider that talks to the local key-holding proxy (`scripts/ai-proxy.mjs`): the browser never sees the API key. */
import { AiError, postJson, type AiProvider, type AiRequest, type AiResponse } from "./provider";

export class ProxyProvider implements AiProvider {
  readonly id = "proxy";
  readonly label: string;
  readonly isLLM = true;
  private readonly url: string;
  constructor(url = "http://127.0.0.1:8787/chat", label = "Proxy cục bộ (khoá nằm ở máy chủ)") {
    this.url = url;
    this.label = label;
  }

  async call(req: AiRequest, signal?: AbortSignal): Promise<AiResponse> {
    const t0 = Date.now();
    const j = (await postJson(this.url, {}, { system: req.system, user: req.user, maxTokens: req.maxTokens, temperature: req.temperature }, signal)) as { text?: unknown; model?: unknown };
    if (typeof j.text !== "string" || !j.text) throw new AiError("empty completion from proxy");
    return { text: j.text, provider: this.id, model: typeof j.model === "string" ? j.model : "proxy", ms: Date.now() - t0, isLLM: true };
  }
}
