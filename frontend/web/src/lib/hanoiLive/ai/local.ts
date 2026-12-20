/**
 * LocalHeuristicProvider - NOT a language model.  A transparent rule set that reads the same snapshot the remote AI would see and answers in
 * the same `{narrative, directive}` format, so the whole pipeline (prompt -> reply -> parser -> validator -> shield -> confirmation) can be
 * exercised offline and in tests.  Its answers are labelled "bộ phân tích cục bộ - không phải mô hình ngôn ngữ" everywhere in the UI.
 */
import type { AiProvider, AiRequest, AiResponse } from "./provider";
import type { CitySnapshot } from "./prompts";
import { DIRECTIVE_SCHEMA } from "./directive";

const num = (o: Record<string, number | string>, k: string): number => {
  const v = o[k];
  return typeof v === "number" ? v : 0;
};

export class LocalHeuristicProvider implements AiProvider {
  readonly id = "local-heuristic";
  readonly label = "Bộ phân tích cục bộ (quy tắc, không phải mô hình ngôn ngữ)";
  readonly isLLM = false;

  async call(req: AiRequest): Promise<AiResponse> {
    const t0 = Date.now();
    const snap = req.context as CitySnapshot | undefined;
    const text = JSON.stringify(snap ? this.analyse(snap, req.user) : { narrative: "Không có dữ liệu ngữ cảnh để phân tích.", directive: null });
    return { text, provider: this.id, model: "rules-v1", ms: Date.now() - t0, isLLM: false };
  }

  private analyse(s: CitySnapshot, user: string): { narrative: string; directive: object | null } {
    const rain = num(s.environment, "rainMmH");
    const wind = num(s.environment, "windMps");
    const depth = num(s.environment, "maxFloodDepthM");
    const passable = num(s.environment, "roadPassable") || 1;
    const ds2 = num(s.environment, "buildingsDS2plus");
    const queued = num(s.kpi, "queued");
    const veh = Math.max(1, num(s.kpi, "vehicles"));
    const out = num(s.kpi, "outdoors");
    const notes: string[] = [];
    const control: Record<string, number> = {};
    const q = user.toLowerCase();
    if (rain > 30 || wind > 18) {
      notes.push(`Thời tiết xấu (mưa ${rain.toFixed(0)} mm/h, gió ${wind.toFixed(0)} m/s): nên giảm nhu cầu đi lại và khuyến khích trú ẩn.`);
      control.demandThrottle = 0.6;
      control.riskAversion = 1.5;
      control.shelterBoost = 1.5;
      control.metroBias = 0.4;
    }
    if (depth > 0.3 || passable < 0.9) {
      notes.push(`Ngập sâu tối đa ${depth.toFixed(2)} m, ${((1 - passable) * 100).toFixed(0)} % đường tắc vì ngập/chướng ngại: ưu tiên metro và đội dọn dẹp tuyến chính.`);
      control.metroBias = Math.max(control.metroBias ?? 0, 0.6);
      control.speedFactor = 0.8;
    }
    if (queued / veh > 0.25) {
      notes.push(`${((queued / veh) * 100).toFixed(0)} % phương tiện đang xếp hàng: kéo dài chu kỳ đèn và tăng thích nghi có thể giúp.`);
      control.cycleMult = 1.2;
      control.adaptGain = 1.5;
    }
    if (ds2 > 0) notes.push(`${ds2} công trình hư hại từ mức DS2 trở lên; cần kiểm tra an toàn trước khi cho người dân quay lại.`);
    if (out > 0.3 * num(s.kpi, "agents")) notes.push("Hơn 30 % người dân đang ở ngoài trời.");
    if (!notes.length) notes.push("Thành phố vận hành bình thường; không có can thiệp nào được đề xuất.");
    if (/metro|tàu điện/.test(q)) control.metroBias = Math.max(control.metroBias ?? 0, 0.5);
    if (/an toàn|trú|bão|lũ/.test(q)) control.shelterBoost = Math.max(control.shelterBoost ?? 1, 1.4);
    const has = Object.keys(control).length > 0;
    return {
      narrative: `[Bộ phân tích cục bộ - quy tắc, không phải mô hình ngôn ngữ] ${notes.join(" ")}`,
      directive: has ? { schema: DIRECTIVE_SCHEMA, summary: "Gợi ý theo quy tắc cục bộ", control, weight: 0.5, durationMin: 30, params: [], events: [] } : null,
    };
  }
}
