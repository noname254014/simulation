/**
 * The two metro lines in service in Hanoi, from the timetable announced for 2027.  This is a reading of the timetable at the present
 * time, not live tracking: a train's position is interpolated from its departure and the published trip time.
 */
import type { VietnamTime } from "./realtime";

export interface ServiceLine {
  ref: "2A" | "3.1";
  colour: string;
  stations: string[];
  tripMin: number;
}

export const LINES: ServiceLine[] = [
  {
    ref: "2A", colour: "#3fa66a", tripMin: 22,
    stations: ["Cát Linh", "La Thành", "Thái Hà", "Láng", "Thượng Đình", "Vành Đai 3", "Phùng Khoang", "Văn Quán", "Hà Đông", "La Khê", "Văn Khê", "Yên Nghĩa"],
  },
  {
    ref: "3.1", colour: "#d2554a", tripMin: 14,
    stations: ["Nhổn", "Minh Khai", "Phú Diễn", "Cầu Diễn", "Lê Đức Thọ", "Đại học Quốc gia", "Chùa Hà", "Cầu Giấy"],
  },
];

export const TIMETABLE_SOURCE = {
  title: "Hà Nội Metro công bố lịch chạy tàu năm 2027 (CafeF)",
  url: "https://cafef.vn/ha-noi-metro-cong-bo-lich-chay-tau-nam-2027-dieu-chinh-gio-hoat-dong-dip-tet-1882612221439379.chn",
};

/** [first minute of the day, last minute, minutes between departures] */
type Window = [number, number, number];
export interface Service {
  label: string;
  windows: Window[];
}

const h = (hh: number, mm = 0): number => hh * 60 + mm;
const WEEKDAY: Window[] = [[h(5, 30), h(6, 30), 10], [h(6, 30), h(9), 6], [h(9), h(16, 30), 10], [h(16, 30), h(19, 30), 6], [h(19, 30), h(22), 15]];
const DAY_OFF: Window[] = [[h(5, 30), h(22), 10]]; // headway as published; the hours are assumed equal to weekdays
const TET_2027: Record<string, Window[]> = {
  "2-4": [[h(5, 30), h(20, 30), 10], [h(20, 30), h(22), 15]],
  "2-5": [[h(5, 30), h(17), 10], [h(17), h(19), 15]],
  "2-6": [[h(10), h(18), 10]],
  "2-7": [[h(8), h(19), 10]],
  "2-8": [[h(6), h(20), 10]],
};
const FIXED_HOLIDAYS = new Set(["1-1", "4-30", "5-1", "9-2"]);

export function serviceOn(t: VietnamTime): Service {
  const key = `${t.month}-${t.day}`;
  if (t.year === 2027 && TET_2027[key]) return { label: "Lịch Tết 2027", windows: TET_2027[key]! };
  if (FIXED_HOLIDAYS.has(key)) return { label: "Ngày lễ", windows: DAY_OFF };
  if (t.weekday === 0 || t.weekday === 6) return { label: "Cuối tuần", windows: DAY_OFF };
  return { label: "Ngày thường", windows: WEEKDAY };
}

/** Departure minutes from each terminus. */
export function departures(service: Service): number[] {
  const out: number[] = [];
  service.windows.forEach(([from, to, every], i) => {
    const last = i === service.windows.length - 1;
    for (let m = from; last ? m <= to : m < to; m += every) out.push(m);
  });
  return out;
}

/** Share of the trip covered by every train under way at `minute` (the same in both directions). */
export function underWay(service: Service, line: ServiceLine, minute: number): number[] {
  return departures(service).filter((d) => d <= minute && minute < d + line.tripMin).map((d) => (minute - d) / line.tripMin);
}

export function nextDeparture(service: Service, minute: number): number | null {
  return departures(service).find((d) => d > minute) ?? null;
}
