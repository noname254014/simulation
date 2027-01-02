/**
 * Preset scenarios.  The first eight reproduce `public/city/index.json` (the Python `city_scenarios.py` set) with the same numbers, written in
 * the replay-style keys on purpose so the plugins' `normalize` paths stay exercised; the last three are new to the live city.
 * All numbers are label U (plausible, not calibrated).
 */
import "./builtin";
import { makeScenario, type ScenarioDef } from "./scenario";

type Raw = Record<string, unknown>;
const mk = (id: string, name: string, description: string, durationS: number, events: Raw[]): ScenarioDef => {
  const { def, warnings } = makeScenario(id, name, description, durationS, events, "preset");
  if (warnings.length) throw new Error(`preset ${id}: ${warnings.join("; ")}`);
  return def;
};

export const PRESETS: ScenarioDef[] = [
  mk("baseline", "Ngày bình thường", "Không sự kiện: thành phố yên bình, người và xe đi lại theo thói quen.", 3600, []),
  mk("heavy_rain", "Mưa lớn gây ngập úng", "200 mm trong 70 phút; nước tràn từ phần mưa vượt thấm và cống, đường ngập giảm tốc / đóng, ga ngầm ngập thì bỏ ga.", 5400, [
    { type: "rain", t0_s: 300, duration_s: 4200, total_mm: 200, label: "Mưa lớn" },
    { type: "ped", t0_s: 300, t1_s: 5400, activity: 0.5 },
  ]),
  mk("typhoon", "Bão + mất điện + cây đổ", "Mưa 220 mm, gió 27 m/s: kính vỡ, mái bay, cây và biển quảng cáo đổ, mất điện làm đèn thành đèn nhường đường, bơm dừng.", 5400, [
    { type: "wind", t0_s: 300, t1_s: 5400, speed_mps: 27 },
    { type: "rain", t0_s: 300, duration_s: 4500, total_mm: 220, label: "Mưa bão" },
    { type: "trees", t0_s: 900, t1_s: 4200, prob: 0.04, label: "Cây đổ" },
    { type: "blackout", t0_s: 1200, t1_s: 4200, t_ups_s: 300, label: "Mất điện diện rộng", signals: true, pumps: true, metro: true, fraction: 1 },
    { type: "ped", t0_s: 300, t1_s: 5400, activity: 0.1 },
  ]),
  mk("river_flood", "Lũ sông tràn bờ", "Nước sông tràn qua bờ, lan vào nội đô theo địa hình (DEM tổng hợp); sau 5000 s lưu lượng rút dần trong 15 phút.", 6000, [
    { type: "river_overflow", t0_s: 600, t1_s: 5000, q_m3_s: 60, ramp_s: 900, label: "Tràn bờ" },
    { type: "ped", t0_s: 900, t1_s: 5400, activity: 0.6 },
  ]),
  mk("accident", "Tai nạn giữa giờ cao điểm", "Một trục chính bị đóng 30 phút do tai nạn (hai xe chắn ngang), một đường phụ giảm năng lực.", 3600, [
    { type: "accident", t0_s: 600, t1_s: 2400, highway: "primary", label: "Tai nạn" },
    { type: "closure", t0_s: 600, t1_s: 2400, n: 1, highway: ["secondary"], capacity_factor: 0.5, label: "Hiện trường lấn làn" },
  ]),
  mk("metro_outage", "Sự cố metro", "Tuyến dừng 25 phút: hàng đợi sân ga tăng, một phần hành khách chuyển sang đường bộ.", 3600, [
    { type: "metro", t0_s: 600, t1_s: 2100, line: "*", status: "closed", label: "Dừng tuyến" },
  ]),
  mk("big_event", "Sự kiện đông người", "Nhu cầu đi về khu trung tâm gấp 3, lượng khách metro gấp 2.", 3600, [
    { type: "surge", t0_s: 900, t1_s: 2700, factor: 3, metro_factor: 2, target: "centre", label: "Sự kiện lớn" },
  ]),
  mk("compound", "Thảm họa kép", "Bão + lũ sông + cây đổ + mất điện + đóng đường + nhu cầu tăng: các sự kiện chồng lên nhau.", 6000, [
    { type: "wind", t0_s: 300, t1_s: 5400, speed_mps: 25 },
    { type: "rain", t0_s: 300, duration_s: 4500, total_mm: 260 },
    { type: "river_overflow", t0_s: 1200, t1_s: 5000, q_m3_s: 80, ramp_s: 900 },
    { type: "trees", t0_s: 900, t1_s: 4200, prob: 0.03 },
    { type: "blackout", t0_s: 1500, t1_s: 4500, t_ups_s: 300, signals: true, pumps: true, metro: true, fraction: 1 },
    { type: "closure", t0_s: 1000, t1_s: 3000, n: 1, highway: ["primary"], capacity_factor: 0 },
    { type: "surge", t0_s: 600, t1_s: 2400, factor: 2, metro_factor: 1.5, target: "centre" },
    { type: "ped", t0_s: 300, t1_s: 5400, activity: 0.15 },
  ]),
  mk("fire_downtown", "Cháy lớn trong khu dân cư", "Một tòa nhà cháy 40 phút: phong tỏa đường quanh hiện trường, lửa lan sang nhà bên, đám đông tụ tập xem.", 4200, [
    { type: "fire", t0: 300, t1: 2700, radiusM: 140, intensity: 0.9, spread: 0.5, kind: "any", label: "Cháy nhà" },
    { type: "crowd", t0: 600, t1: 2400, factor: 5, radiusM: 200, label: "Người tụ tập" },
  ]),
  mk("heat_storm", "Nắng nóng rồi dông", "Nắng nóng +8 °C làm người dân giảm đi lại; dông kèm gió giật 20 m/s sau đó.", 6000, [
    { type: "heat", t0: 0, t1: 2400, anomalyC: 8, label: "Nắng nóng" },
    { type: "wind", t0: 2700, t1: 4500, speedMps: 20, label: "Gió dông" },
    { type: "rain", t0: 2700, t1: 4500, totalMm: 70, label: "Mưa dông" },
  ]),
  mk("quake_near", "Động đất Mw 5,5 cách 10 km", "Kịch bản giả định: rung chấn theo công thức công bố, nhà hư hại theo đường cong HAZUS (loại nhà giả định); gạch đá chắn đường, cháy, mất điện, người ra ngoài. Không phải dự báo.", 3600, [
    { type: "quake", t0: 300, t1: 3600, magnitude: 5.5, distanceKm: 10, label: "Động đất" },
  ]),
  mk("quake_strong", "Động đất Mw 6,5 cách 15 km (trường hợp xấu)", "Kịch bản giả định ở mức nặng để thử khả năng ứng phó. Không phải trận động đất được dự báo cho Hà Nội.", 3600, [
    { type: "quake", t0: 300, t1: 3600, magnitude: 6.5, distanceKm: 15, shakeS: 35, fires: 3, aftershocks: 4, label: "Động đất mạnh" },
  ]),
  mk("fog_morning", "Sương mù dày buổi sáng", "Sương mù mật độ 0,9 làm xe chạy chậm; cao điểm sáng.", 3600, [
    { type: "fog", t0: 0, t1: 3000, density: 0.9, label: "Sương mù" },
  ]),
];

export function presetById(id: string): ScenarioDef | undefined {
  return PRESETS.find((p) => p.id === id);
}
