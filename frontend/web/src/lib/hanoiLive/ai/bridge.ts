/**
 * AiBridge: the single entry point the UI uses to consult the external AI.  It builds the prompt, calls the selected provider with a timeout and
 * one retry, parses + validates the reply and records an auditable `AiOutcome`.  It never applies anything itself.
 */
import { parseReply, type Directive } from "./directive";
import { AiError, redact, type AiProvider } from "./provider";
import type { AiPhase, CitySnapshot } from "./prompts";
import { systemPrompt, userPrompt } from "./prompts";

export interface AiOutcome {
  phase: AiPhase;
  ok: boolean;
  narrative: string;
  directive: Directive | null;
  warnings: string[];
  provider: string;
  providerLabel: string;
  model: string;
  isLLM: boolean;
  ms: number;
  error?: string;
  /** simulated time of the request (for the timeline) */
  simT: number;
}

export class AiBridge {
  provider: AiProvider;
  timeoutMs = 30000;
  maxTokens = 1200;
  temperature = 0.2;
  readonly history: AiOutcome[] = [];

  constructor(provider: AiProvider) {
    this.provider = provider;
  }

  async ask(phase: AiPhase, prompt: string, snap: CitySnapshot): Promise<AiOutcome> {
    const base = { phase, provider: this.provider.id, providerLabel: this.provider.label, isLLM: this.provider.isLLM, simT: snap.t };
    const req = { system: systemPrompt(), user: userPrompt(phase, prompt, snap), maxTokens: this.maxTokens, temperature: this.temperature, context: snap };
    let lastErr = "";
    for (let attempt = 0; attempt < 2; attempt++) {
      const ctl = new AbortController();
      const timer = setTimeout(() => ctl.abort(), this.timeoutMs);
      try {
        const res = await this.provider.call(req, ctl.signal);
        clearTimeout(timer);
        const parsed = parseReply(res.text);
        const out: AiOutcome = { ...base, ok: true, narrative: parsed.narrative, directive: parsed.directive, warnings: parsed.warnings, model: res.model, ms: res.ms };
        this.push(out);
        return out;
      } catch (e) {
        clearTimeout(timer);
        lastErr = e instanceof AiError ? e.message : redact(String((e as Error)?.message ?? e));
        const st = e instanceof AiError ? e.status : undefined;
        if (st !== undefined && st >= 400 && st < 500 && st !== 429) break; // client errors will not heal on retry
      }
    }
    const fail: AiOutcome = { ...base, ok: false, narrative: "", directive: null, warnings: [], model: "-", ms: 0, error: lastErr };
    this.push(fail);
    return fail;
  }

  private push(o: AiOutcome): void {
    this.history.push(o);
    if (this.history.length > 60) this.history.shift();
  }
}


