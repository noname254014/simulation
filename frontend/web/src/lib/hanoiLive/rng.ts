/**
 * Deterministic pseudo random numbers for the live city engine.
 *
 * xoshiro128** (Blackman & Vigna 2018) seeded through SplitMix32.  Every subsystem of the engine owns a *forked* stream
 * (`rng.fork("traffic")`), so adding a random call to one module never changes the draws of another and a run is
 * reproducible from `(seed, parameters, scenario)` alone (project rule AP-05 / RUL-26: no wall clock, no Math.random in the core).
 */

export function hashString(s: string): number {
  let h = 2166136261 >>> 0; // FNV-1a
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619) >>> 0;
  }
  return h >>> 0;
}

function splitmix32(state: { v: number }): number {
  state.v = (state.v + 0x9e3779b9) | 0;
  let z = state.v;
  z = Math.imul(z ^ (z >>> 16), 0x85ebca6b);
  z = Math.imul(z ^ (z >>> 13), 0xc2b2ae35);
  return (z ^ (z >>> 16)) >>> 0;
}

export class Rng {
  private a: number;
  private b: number;
  private c: number;
  private d: number;
  private spare: number | null = null;
  readonly seed: number;

  constructor(seed: number) {
    this.seed = seed >>> 0;
    const st = { v: this.seed };
    this.a = splitmix32(st);
    this.b = splitmix32(st);
    this.c = splitmix32(st);
    this.d = splitmix32(st);
    if ((this.a | this.b | this.c | this.d) === 0) this.a = 1;
  }

  /** Independent child stream named `label` (deterministic function of this stream's seed and the label). */
  fork(label: string | number): Rng {
    return new Rng((this.seed ^ Math.imul(typeof label === "number" ? label + 1 : hashString(label), 0x9e3779b1)) >>> 0);
  }

  private u32(): number {
    const r = Math.imul(this.b, 5);
    const res = Math.imul((r << 7) | (r >>> 25), 9) >>> 0;
    const t = this.b << 9;
    this.c ^= this.a;
    this.d ^= this.b;
    this.b ^= this.c;
    this.a ^= this.d;
    this.c ^= t;
    this.d = (this.d << 11) | (this.d >>> 21);
    return res;
  }

  /** Uniform in [0, 1). */
  next(): number {
    return this.u32() / 4294967296;
  }

  range(lo: number, hi: number): number {
    return lo + (hi - lo) * this.next();
  }

  int(n: number): number {
    return Math.floor(this.next() * n);
  }

  chance(p: number): boolean {
    return this.next() < p;
  }

  pick<T>(arr: readonly T[]): T {
    return arr[this.int(arr.length)]!;
  }

  /** Standard normal (Box-Muller with spare). */
  normal(mu = 0, sd = 1): number {
    if (this.spare !== null) {
      const z = this.spare;
      this.spare = null;
      return mu + sd * z;
    }
    let u = 0;
    while (u < 1e-12) u = this.next();
    const v = this.next();
    const r = Math.sqrt(-2 * Math.log(u));
    this.spare = r * Math.sin(2 * Math.PI * v);
    return mu + sd * r * Math.cos(2 * Math.PI * v);
  }

  /** Normal truncated to [lo, hi] by clamping (cheap and adequate for behavioural parameters). */
  normalClamped(mu: number, sd: number, lo: number, hi: number): number {
    return Math.min(hi, Math.max(lo, this.normal(mu, sd)));
  }

  lognormal(mu: number, sigma: number): number {
    return Math.exp(this.normal(mu, sigma));
  }

  exp(mean: number): number {
    let u = 0;
    while (u < 1e-12) u = this.next();
    return -mean * Math.log(u);
  }

  /** Standard Gumbel(0, 1): the random utility term of a multinomial logit model. */
  gumbel(): number {
    let u = 0;
    while (u < 1e-12) u = this.next();
    return -Math.log(-Math.log(u));
  }

  /** Index drawn with probability proportional to `w` (all weights >= 0); -1 when the total is 0. */
  weighted(w: ArrayLike<number>): number {
    let tot = 0;
    for (let i = 0; i < w.length; i++) tot += w[i]!;
    if (!(tot > 0)) return -1;
    let r = this.next() * tot;
    for (let i = 0; i < w.length; i++) {
      r -= w[i]!;
      if (r < 0) return i;
    }
    return w.length - 1;
  }
}
