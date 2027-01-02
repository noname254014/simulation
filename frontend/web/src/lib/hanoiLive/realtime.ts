/** Wall-clock time in Hanoi (UTC+7, no daylight saving), used to start the city at the present hour. */
export interface VietnamTime {
  year: number;
  month: number; // 1..12
  day: number;
  /** 0 = Sunday */
  weekday: number;
  /** hour of the day with fraction, [0, 24) */
  hour: number;
}

export function vietnamNow(nowMs: number = Date.now()): VietnamTime {
  const d = new Date(nowMs + 7 * 3_600_000);
  return {
    year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, day: d.getUTCDate(), weekday: d.getUTCDay(),
    hour: d.getUTCHours() + d.getUTCMinutes() / 60 + d.getUTCSeconds() / 3600,
  };
}

/** The simulated clock counts as "real time" while it is within a few minutes of the wall clock. */
export function followsRealTime(simHour: number, realHour: number, toleranceMin = 3): boolean {
  const diff = Math.abs(simHour - realHour);
  return Math.min(diff, 24 - diff) * 60 <= toleranceMin;
}
