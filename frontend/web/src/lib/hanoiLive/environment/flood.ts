/**
 * Pluvial + fluvial flood solver on the terrain grid: the local-inertial shallow-water scheme of Bates, Horritt & Fewtrell (2010,
 * J. Hydrology 387, "A simple inertial formulation of the shallow water equations for efficient two-dimensional flood inundation
 * modelling", LISFLOOD-FP), extended with integral porosity for buildings (Sanders, Schubert & Gallegos 2008).
 *
 * Face discharge per unit width q (m2/s) between cells i, j with free-surface elevation eta = z + h:
 *     hf    = max(eta_i, eta_j) - max(z_i, z_j)
 *     q'    = ( q - g hf dt (eta_j - eta_i)/dx ) / ( 1 + g dt n^2 |q| / hf^(7/3) )         (semi-implicit friction)
 * clipped by a Froude limit and by the volume available in the donor cell.  Depth update (open-area depth h, porosity phi):
 *     h_i += dt * ( sum_faces +/- q phiF dx ) / (dx^2 phi_i) + sources
 * Sources: rain (roof run-off joins the open area), infiltration on unpaved soil (falls as the soil saturates), storm drains on paved cells
 * (capacity reduced by `clog`, which the debris physics raises when litter lodges on a drain), a river-overflow inflow Q over the bank band.
 * Time step: the 2-D limit of the inertial scheme, dt <= CFL / (sqrt(g h_max) sqrt(1/dx^2 + 1/dy^2)) with CFL = 0.7 (the same form as the
 * Python reference solver `simulation-core/urban_flood2d.py`), h_max over every cell including lake and river, and never longer than
 * MAX_SUBSTEP_S.  `step(dt)` covers `dt` with EQUAL sub-steps.  Neither rule is cosmetic: the forward-backward update is stable for a constant
 * step, but strongly uneven steps (e.g. a long one followed by a short remainder) can amplify waves without bound.  Keeping sub-steps equal
 * within a call and short (0.5 s, the live city's step) keeps them nearly uniform however the caller slices time (tested for several patterns).
 * Depths and face discharges are stored in double precision so that the volume balance closes to round-off.  Closed outer boundary.
 * Verified by tools/flood_numerics_test.ts (lake at rest, analytic seiche, conservation, reference solver); scenarios in tools/env_test.ts.
 * All coefficients are label U (not calibrated); the DEM is synthetic.
 */
import type { Terrain } from "./terrain";

const G = 9.81;
const HMIN = 0.002;
const CFL = 0.7;
const MAX_SUBSTEP_S = 0.5;
/** Safety cap of sub-steps in one `step()` call (far above any realistic `dt`): the solver throws instead of silently skipping time. */
const MAX_SUBSTEPS = 1_000_000;

export interface FloodStats {
  volumeM3: number; // water standing outside the permanent lake / river cells
  maxDepth: number;
  meanDepthWet: number;
  inundatedKm2: number; // cells with depth > 0.1 m outside permanent water
  rainVolM3: number;
  inflowVolM3: number;
  drainedVolM3: number;
  infiltratedVolM3: number;
  lakeGainM3: number; // net water gained by the lake (excluding rain falling on it)
  riverSinkM3: number; // net water that left the land through the permanent river stage (Dirichlet)
}

export class Flood {
  readonly h: Float64Array;
  readonly qx: Float64Array;
  readonly qy: Float64Array;
  readonly peak: Float32Array; // maximum depth reached in each cell
  readonly clog: Float32Array; // storm-drain clogging 0..1 (written by debris)
  readonly wet: Float32Array; // soil saturation 0..1
  readonly stats: FloodStats = { volumeM3: 0, maxDepth: 0, meanDepthWet: 0, inundatedKm2: 0, rainVolM3: 0, inflowVolM3: 0, drainedVolM3: 0, infiltratedVolM3: 0, lakeGainM3: 0, riverSinkM3: 0 };
  overflowQ = 0; // m3/s over the river bank band (scenario)
  drainMmH = 40;
  pumpQ = 0; // pumping stations (m3/s), removes water from flooded cells in proportion to the excess depth
  infiltrationMmH = 10;
  readonly sources: { cell: number; q: number }[] = []; // extra point inflows (m3/s)
  private readonly t: Terrain;
  private readonly nMan: Float32Array;
  private readonly outV: Float64Array;
  private simTime = 0;
  private lakeVol0 = 0;
  private lakeRainV = 0;
  private riverSink = 0;

  /** `roughness` multiplies every Manning coefficient (1 = the values below); the ensemble uses it as an uncertain factor. */
  constructor(terrain: Terrain, opts: { roughness?: number } = {}) {
    const rough = opts.roughness ?? 1;
    if (!(rough > 0 && rough < Infinity)) throw new RangeError(`Flood: roughness multiplier must be > 0, got ${rough}`);
    this.t = terrain;
    const n = terrain.grid.n;
    this.h = new Float64Array(n);
    this.qx = new Float64Array(n);
    this.qy = new Float64Array(n);
    this.peak = new Float32Array(n);
    this.clog = new Float32Array(n);
    this.wet = new Float32Array(n).fill(0.25);
    this.nMan = new Float32Array(n);
    this.outV = new Float64Array(n);
    const area0 = terrain.grid.dx * terrain.grid.dx;
    for (let k = 0; k < n; k++) {
      this.nMan[k] = (terrain.water[k] ? 0.03 : terrain.paved[k] ? 0.025 : 0.06) * rough;
      if (terrain.water[k] === 1) {
        this.h[k] = Math.max(0, terrain.lakeSurface - terrain.z[k]!);
        this.lakeVol0 += this.h[k]! * terrain.phi[k]! * area0;
      }
      else if (terrain.water[k] === 2) this.h[k] = Math.max(0, terrain.riverSurface - terrain.z[k]!);
    }
  }

  /** Total standing volume outside the permanent water bodies (m3). */
  standingVolume(): number {
    const { grid, phi, water } = this.t;
    const a = grid.dx * grid.dx;
    let v = 0;
    for (let k = 0; k < grid.n; k++) if (!water[k]) v += this.h[k]! * phi[k]! * a;
    return v;
  }

  /** Largest stable sub-step (s) for the current depths. */
  maxStableDt(): number {
    let hmax = 0.05;
    for (let k = 0; k < this.h.length; k++) if (this.h[k]! > hmax) hmax = this.h[k]!;
    const dx = this.t.grid.dx; // square cells: dy = dx
    return (CFL * dx) / (Math.sqrt(G * hmax) * Math.SQRT2);
  }

  /** Advance by exactly `dt` seconds, in sub-steps within the stability limit (re-evaluated before every sub-step). */
  step(dt: number, rainMmH: number): void {
    if (!(dt >= 0 && dt < Infinity)) throw new RangeError(`Flood.step: dt must be finite and >= 0, got ${dt}`);
    if (!(rainMmH >= 0 && rainMmH < Infinity)) throw new RangeError(`Flood.step: rain must be finite and >= 0, got ${rainMmH}`);
    let remaining = dt;
    for (let done = 0; remaining > 1e-9; done++) {
      if (done >= MAX_SUBSTEPS) throw new Error(`Flood.step: ${MAX_SUBSTEPS} sub-steps were not enough for dt = ${dt} s`);
      // split what is left into equal parts no longer than the limit (see the note on stability at the top of this file)
      const d = remaining / Math.max(1, Math.ceil(remaining / Math.min(MAX_SUBSTEP_S, this.maxStableDt()) - 1e-9));
      this.substep(d, rainMmH);
      remaining -= d;
    }
  }

  private substep(dt: number, rainMmH: number): void {
    const { grid, z, phi, water, paved } = this.t;
    const { nx, ny, dx } = grid;
    const h = this.h;
    const qx = this.qx;
    const qy = this.qy;
    const out = this.outV;
    out.fill(0);
    // --- x faces ---------------------------------------------------------------------------------------------------------------------
    for (let j = 0; j < ny; j++) {
      for (let i = 0; i < nx - 1; i++) {
        const a = j * nx + i;
        const b = a + 1;
        const za = z[a]!;
        const zb = z[b]!;
        const ea = za + h[a]!;
        const eb = zb + h[b]!;
        const hf = Math.max(ea, eb) - Math.max(za, zb);
        if (hf <= HMIN) {
          qx[a] = 0;
          continue;
        }
        const nn = 0.5 * (this.nMan[a]! + this.nMan[b]!);
        const q = qx[a]!;
        let qn = (q - G * hf * dt * ((eb - ea) / dx)) / (1 + (G * dt * nn * nn * Math.abs(q)) / (hf * hf * Math.cbrt(hf))); // hf^(7/3), 2.7x faster than pow
        const qf = 0.8 * hf * Math.sqrt(G * hf);
        qn = Math.max(-qf, Math.min(qf, qn));
        qx[a] = qn;
        const f = Math.min(phi[a]!, phi[b]!);
        const vol = Math.abs(qn) * dt * dx * f;
        if (qn > 0) out[a]! += vol;
        else out[b]! += vol;
      }
    }
    // --- y faces ---------------------------------------------------------------------------------------------------------------------
    for (let j = 0; j < ny - 1; j++) {
      for (let i = 0; i < nx; i++) {
        const a = j * nx + i;
        const b = a + nx;
        const za = z[a]!;
        const zb = z[b]!;
        const ea = za + h[a]!;
        const eb = zb + h[b]!;
        const hf = Math.max(ea, eb) - Math.max(za, zb);
        if (hf <= HMIN) {
          qy[a] = 0;
          continue;
        }
        const nn = 0.5 * (this.nMan[a]! + this.nMan[b]!);
        const q = qy[a]!;
        let qn = (q - G * hf * dt * ((eb - ea) / dx)) / (1 + (G * dt * nn * nn * Math.abs(q)) / (hf * hf * Math.cbrt(hf))); // hf^(7/3), 2.7x faster than pow
        const qf = 0.8 * hf * Math.sqrt(G * hf);
        qn = Math.max(-qf, Math.min(qf, qn));
        qy[a] = qn;
        const f = Math.min(phi[a]!, phi[b]!);
        const vol = Math.abs(qn) * dt * dx * f;
        if (qn > 0) out[a]! += vol;
        else out[b]! += vol;
      }
    }
    // --- volume limiter: a cell cannot give more than it holds -------------------------------------------------------------------------
    const area = dx * dx;
    for (let j = 0; j < ny; j++) {
      for (let i = 0; i < nx - 1; i++) {
        const a = j * nx + i;
        const q = qx[a]!;
        if (q === 0) continue;
        const d = q > 0 ? a : a + 1;
        const have = h[d]! * phi[d]! * area;
        if (out[d]! > have && out[d]! > 0 && water[d] !== 2) qx[a] = q * (have / out[d]!);
      }
    }
    for (let j = 0; j < ny - 1; j++) {
      for (let i = 0; i < nx; i++) {
        const a = j * nx + i;
        const q = qy[a]!;
        if (q === 0) continue;
        const d = q > 0 ? a : a + nx;
        const have = h[d]! * phi[d]! * area;
        if (out[d]! > have && out[d]! > 0 && water[d] !== 2) qy[a] = q * (have / out[d]!);
      }
    }
    // --- continuity ------------------------------------------------------------------------------------------------------------------
    for (let j = 0; j < ny; j++) {
      for (let i = 0; i < nx; i++) {
        const a = j * nx + i;
        let dv = 0;
        if (i < nx - 1) dv -= qx[a]! * Math.min(phi[a]!, phi[a + 1]!);
        if (i > 0) dv += qx[a - 1]! * Math.min(phi[a]!, phi[a - 1]!);
        if (j < ny - 1) dv -= qy[a]! * Math.min(phi[a]!, phi[a + nx]!);
        if (j > 0) dv += qy[a - nx]! * Math.min(phi[a]!, phi[a - nx]!);
        const next = h[a]! + (dt * dv) / (dx * phi[a]!);
        // a river cell may be drawn below zero inside one sub-step: the Dirichlet reset below books the whole exchange, so no water appears
        h[a] = water[a] === 2 ? next : Math.max(0, next);
      }
    }
    // --- sources / sinks -------------------------------------------------------------------------------------------------------------
    const rain = (rainMmH / 3.6e6) * dt;
    const infil = (this.infiltrationMmH / 3.6e6) * dt;
    const drain = (this.drainMmH / 3.6e6) * dt;
    let rainV = 0;
    let drV = 0;
    let infV = 0;
    for (let a = 0; a < h.length; a++) {
      const w = water[a]!;
      if (w === 2) continue;
      const p = phi[a]!;
      if (rain > 0) {
        h[a] = h[a]! + rain / p;
        if (w === 0) rainV += rain * area;
        else if (w === 1) this.lakeRainV += rain * area;
      }
      if (w === 1) continue; // lake: rain only
      const ha = h[a]!;
      if (ha <= 0) continue;
      if (paved[a] || p < 0.95) {
        // storm drains: full capacity on the carriageway, 35 % in built-up blocks (gullies, courtyards), none on open soil
        const d = Math.min(ha * p, drain * (paved[a] ? 1 : 0.35) * (1 - this.clog[a]!) * (ha > 0.003 ? 1 : 0));
        h[a] = ha - d / p;
        drV += d * area;
      } else {
        const wet = this.wet[a]!;
        const d = Math.min(ha * p, infil * (1 - wet));
        h[a] = ha - d / p;
        infV += d * area;
      }
    }
    if (this.overflowQ > 0 && this.t.bankCells.length) {
      const per = (this.overflowQ * dt) / this.t.bankCells.length;
      for (const c of this.t.bankCells) h[c] = h[c]! + per / (area * phi[c]!);
      this.stats.inflowVolM3 += this.overflowQ * dt;
    }
    for (const s of this.sources) {
      h[s.cell] = h[s.cell]! + (s.q * dt) / (area * phi[s.cell]!);
      this.stats.inflowVolM3 += s.q * dt;
    }
    // permanent river stage
    for (let a = 0; a < h.length; a++) {
      if (water[a] !== 2) continue;
      const nh = Math.max(0, this.t.riverSurface - z[a]!);
      this.riverSink += (h[a]! - nh) * phi[a]! * area;
      h[a] = nh;
    }
    // soil saturation and peak depth
    const wetUp = (rainMmH / 3600) * 0.04 + 0.0008;
    for (let a = 0; a < h.length; a++) {
      const ha = h[a]!;
      if (ha > this.peak[a]!) this.peak[a] = ha;
      if (!paved[a] && !water[a]) {
        const w0 = this.wet[a]!;
        this.wet[a] = Math.min(1, Math.max(0, w0 + dt * ((ha > 0.005 || rainMmH > 1 ? wetUp : 0) * (1 - w0) - 1.2e-5 * w0)));
      }
    }
    if (this.pumpQ > 0) {
      let wsum = 0;
      for (let a = 0; a < h.length; a++) if (!water[a] && h[a]! > 0.05) wsum += (h[a]! - 0.05) * phi[a]! * area;
      if (wsum > 0) {
        const f = Math.min(1, (this.pumpQ * dt) / wsum);
        for (let a = 0; a < h.length; a++) if (!water[a] && h[a]! > 0.05) h[a] = h[a]! - f * (h[a]! - 0.05);
        drV += Math.min(wsum, this.pumpQ * dt);
      }
    }
    this.simTime += dt;
    const st = this.stats;
    st.rainVolM3 += rainV;
    st.drainedVolM3 += drV;
    st.infiltratedVolM3 += infV;
  }

  refreshStats(): void {
    const { grid, phi, water } = this.t;
    const a = grid.dx * grid.dx;
    let vol = 0;
    let mx = 0;
    let wetN = 0;
    let wetSum = 0;
    let inund = 0;
    let lake = 0;
    for (let k = 0; k < grid.n; k++) {
      if (water[k] === 1) lake += this.h[k]! * phi[k]! * a;
      if (water[k]) continue;
      const hk = this.h[k]!;
      vol += hk * phi[k]! * a;
      if (hk > mx) mx = hk;
      if (hk > 0.03) {
        wetN++;
        wetSum += hk;
      }
      if (hk > 0.1) inund += a;
    }
    const s = this.stats;
    s.volumeM3 = vol;
    s.maxDepth = mx;
    s.meanDepthWet = wetN ? wetSum / wetN : 0;
    s.inundatedKm2 = inund / 1e6;
    s.lakeGainM3 = lake - this.lakeVol0 - this.lakeRainV;
    s.riverSinkM3 = this.riverSink;
  }

  /** Relative mass-balance error  |V - V0 - rain - inflow + drained + infiltrated| / max(1, rain + inflow). */
  massError(): number {
    const s = this.stats;
    this.refreshStats();
    const v = s.volumeM3 + s.lakeGainM3 + s.riverSinkM3;
    const input = s.rainVolM3 + s.inflowVolM3;
    return Math.abs(v - (input - s.drainedVolM3 - s.infiltratedVolM3)) / Math.max(1, input);
  }

  depthAt(x: number, y: number): number {
    const c = this.t.grid.cellOf(x, y);
    return c < 0 ? 0 : this.h[c]!;
  }

  /** Flow velocity (m/s) at cell `c` from the face discharges (zero in nearly dry cells). */
  velocity(c: number, out: { u: number; v: number }): void {
    const { nx, ny } = this.t.grid;
    const hc = this.h[c]!;
    if (hc < 0.03) {
      out.u = 0;
      out.v = 0;
      return;
    }
    const i = c % nx;
    const j = (c / nx) | 0;
    const ql = i > 0 ? this.qx[c - 1]! : 0;
    const qr = i < nx - 1 ? this.qx[c]! : 0;
    const qb = j > 0 ? this.qy[c - nx]! : 0;
    const qt = j < ny - 1 ? this.qy[c]! : 0;
    out.u = (0.5 * (ql + qr)) / hc;
    out.v = (0.5 * (qb + qt)) / hc;
  }
}
