/**
 * Weather of the living city: rain intensity, mean wind with Ornstein-Uhlenbeck gusts, fog and heat.
 *
 *   rain:  first-order relaxation (tau = 30 s) towards the target set by scenario events / the calm default (0 mm/h)
 *   wind:  V(t) = max(0, Vmean + g(t)),   dg = -(g / tau) dt + sigma sqrt(2 dt / tau) N(0, 1),   tau = 8 s, sigma = 0.10 Vmean + 0.3
 *          (gust factor ~ 1.4-1.5 at 2 sigma, in the range of 3-s gust / 10-min mean ratios of tropical cyclones; label U)
 *   direction: slow random veer (rad/sqrt(s))
 * All draws come from a forked `Rng`, so a seed reproduces the same storm.
 */
import type { Rng } from "../rng";

export interface WeatherTargets {
  rainMmH: number;
  windMps: number;
  windDir: number; // radians, direction the wind blows TOWARDS (0 = east, pi/2 = north)
  fog: number; // 0..1
  heatC: number; // temperature anomaly (deg C)
}

export class Weather {
  rainMmH = 0;
  windMean = 2;
  gust = 0;
  wind = 2; // instantaneous speed at 10 m (m/s)
  windDir = 0.6;
  fog = 0;
  heatC = 0;
  cumRainMm = 0;
  peakWind = 2;
  peakRain = 0;
  readonly target: WeatherTargets = { rainMmH: 0, windMps: 2, windDir: 0.6, fog: 0, heatC: 0 };
  private readonly rng: Rng;

  constructor(rng: Rng) {
    this.rng = rng.fork("weather");
  }

  get windU(): number {
    return Math.cos(this.windDir) * this.wind;
  }
  get windV(): number {
    return Math.sin(this.windDir) * this.wind;
  }
  /** Darkness of the sky (0 bright .. 1 storm dark) for the renderer. */
  get storm(): number {
    return Math.min(1, this.rainMmH / 60 + Math.max(0, this.windMean - 8) / 30 + this.fog * 0.2);
  }

  step(dt: number): void {
    const T = this.target;
    this.rainMmH += (T.rainMmH - this.rainMmH) * Math.min(1, dt / 30);
    if (this.rainMmH < 0.02 && T.rainMmH === 0) this.rainMmH = 0;
    this.windMean += (T.windMps - this.windMean) * Math.min(1, dt / 40);
    const tau = 8;
    const sigma = 0.1 * this.windMean + 0.3;
    this.gust += -(this.gust / tau) * dt + sigma * Math.sqrt((2 * dt) / tau) * this.rng.normal();
    this.wind = Math.max(0, this.windMean + this.gust);
    this.windDir += (T.windDir - this.windDir) * Math.min(1, dt / 120) + 0.01 * Math.sqrt(dt) * this.rng.normal();
    this.fog += (T.fog - this.fog) * Math.min(1, dt / 60);
    this.heatC += (T.heatC - this.heatC) * Math.min(1, dt / 120);
    this.cumRainMm += (this.rainMmH * dt) / 3600;
    if (this.wind > this.peakWind) this.peakWind = this.wind;
    if (this.rainMmH > this.peakRain) this.peakRain = this.rainMmH;
  }
}
