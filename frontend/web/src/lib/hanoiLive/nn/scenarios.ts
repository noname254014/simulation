/**
 * Weather scripts used to train and benchmark the orchestrator (headless, no scenario engine needed).  The interactive scenario engine
 * (events/…) is a superset of this; these few scripts only have to cover calm / rain / typhoon / fog / night storm well enough for the
 * policy to learn the response curves.  `scale` multiplies the intensities (held-out evaluation uses scales the trainer never saw).
 */
export interface WeatherPoint {
  rain: number;
  wind: number;
  windDir: number;
  fog: number;
  heat: number;
  overflowQ: number;
}

export interface WeatherScript {
  id: string;
  title: string;
  hour0: number;
  durationS: number;
  at(t: number, scale: number): WeatherPoint;
}

const ramp = (t: number, a: number, b: number): number => Math.min(1, Math.max(0, (t - a) / (b - a)));
const calmPt = (): WeatherPoint => ({ rain: 0, wind: 2.5, windDir: 0.8, fog: 0, heat: 0, overflowQ: 0 });

export const SCRIPTS: WeatherScript[] = [
  { id: "calm_am", title: "Sáng bình thường (giờ cao điểm)", hour0: 7.0, durationS: 2400, at: () => calmPt() },
  { id: "calm_pm", title: "Chiều bình thường (giờ cao điểm)", hour0: 17.0, durationS: 2400, at: () => calmPt() },
  {
    id: "rain_heavy", title: "Mưa lớn", hour0: 16.0, durationS: 2400,
    at: (t, s) => ({ ...calmPt(), rain: 90 * s * ramp(t, 300, 900) * (1 - ramp(t, 1800, 2300)), wind: 4 + 6 * s * ramp(t, 300, 900) }),
  },
  {
    id: "typhoon", title: "Bão + lũ sông tràn", hour0: 14.0, durationS: 2400,
    at: (t, s) => ({ rain: 110 * s * ramp(t, 200, 700), wind: 3 + 23 * s * ramp(t, 200, 800), windDir: 0.5, fog: 0, heat: 0, overflowQ: 250 * s * ramp(t, 600, 900) }),
  },
  { id: "fog_am", title: "Sương mù sáng sớm", hour0: 6.5, durationS: 2400, at: (t) => ({ ...calmPt(), fog: 0.85 * ramp(t, 0, 300) }) },
  {
    id: "storm_night", title: "Dông đêm", hour0: 21.0, durationS: 2400,
    at: (t, s) => ({ ...calmPt(), rain: 70 * s * ramp(t, 200, 600), wind: 3 + 18 * s * ramp(t, 200, 700) }),
  },
  { id: "light_rain", title: "Mưa nhỏ buổi trưa", hour0: 11.5, durationS: 2400, at: (t, s) => ({ ...calmPt(), rain: 14 * s * ramp(t, 300, 600) }) },
];

export const TRAIN_SCALES = [0.7, 0.9, 1.1];
export const HELDOUT_SCALES = [0.8, 1.0];
