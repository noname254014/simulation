/**
 * Minimal dense network used by the orchestrator: tanh hidden layers, sigmoid output, float64 arithmetic, no allocations after construction.
 * The Python trainer (`simulation-core/neural_orchestrator.py`) implements the same forward pass with numpy; the parity test
 * (`tools/nn_parity.ts` vs `tests/test_neural_orchestrator.py`) checks both agree to 1e-9 on golden vectors.
 *
 * Weights layout: `W[l]` is row-major (out x in), `b[l]` has length out.
 */
import { LAYERS, N_FEATURES, N_OUTPUTS, WEIGHTS_SCHEMA } from "./specs";

export interface WeightsFile {
  schema: string;
  layers: number[];
  W: number[][];
  b: number[][];
  meta?: Record<string, unknown>;
}

export class Mlp {
  readonly layers: number[];
  readonly W: Float64Array[];
  readonly b: Float64Array[];
  private readonly act: Float64Array[];

  constructor(layers: readonly number[] = LAYERS) {
    this.layers = [...layers];
    this.W = [];
    this.b = [];
    this.act = [];
    for (let l = 1; l < layers.length; l++) {
      this.W.push(new Float64Array(layers[l]! * layers[l - 1]!));
      this.b.push(new Float64Array(layers[l]!));
      this.act.push(new Float64Array(layers[l]!));
    }
  }

  static fromJSON(j: WeightsFile): Mlp {
    if (j.schema !== WEIGHTS_SCHEMA) throw new Error(`schema ${j.schema} != ${WEIGHTS_SCHEMA}`);
    if (j.layers[0] !== N_FEATURES || j.layers[j.layers.length - 1] !== N_OUTPUTS) throw new Error("layer sizes do not match the orchestrator contract");
    const m = new Mlp(j.layers);
    for (let l = 0; l < m.W.length; l++) {
      const w = j.W[l];
      const b = j.b[l];
      if (!w || !b || w.length !== m.W[l]!.length || b.length !== m.b[l]!.length) throw new Error(`weights of layer ${l} have the wrong size`);
      for (let i = 0; i < w.length; i++) {
        if (!Number.isFinite(w[i]!)) throw new Error("non-finite weight");
        m.W[l]![i] = w[i]!;
      }
      for (let i = 0; i < b.length; i++) {
        if (!Number.isFinite(b[i]!)) throw new Error("non-finite bias");
        m.b[l]![i] = b[i]!;
      }
    }
    return m;
  }

  toJSON(meta?: Record<string, unknown>): WeightsFile {
    return { schema: WEIGHTS_SCHEMA, layers: [...this.layers], W: this.W.map((w) => Array.from(w)), b: this.b.map((b) => Array.from(b)), meta };
  }

  /** Deterministic Glorot-uniform initialisation from a seed (used by tests and as the starting point of the trainer). */
  initGlorot(rand: () => number): void {
    for (let l = 0; l < this.W.length; l++) {
      const nin = this.layers[l]!;
      const nout = this.layers[l + 1]!;
      const lim = Math.sqrt(6 / (nin + nout));
      for (let i = 0; i < this.W[l]!.length; i++) this.W[l]![i] = (rand() * 2 - 1) * lim;
      this.b[l]!.fill(0);
    }
  }

  /** Forward pass; the returned array is reused between calls (copy it if you keep it). */
  forward(x: ArrayLike<number>): Float64Array {
    let inp: ArrayLike<number> = x;
    const L = this.W.length;
    for (let l = 0; l < L; l++) {
      const nin = this.layers[l]!;
      const nout = this.layers[l + 1]!;
      const W = this.W[l]!;
      const b = this.b[l]!;
      const out = this.act[l]!;
      for (let o = 0; o < nout; o++) {
        let s = b[o]!;
        const row = o * nin;
        for (let i = 0; i < nin; i++) s += W[row + i]! * inp[i]!;
        out[o] = l === L - 1 ? 1 / (1 + Math.exp(-s)) : Math.tanh(s);
      }
      inp = out;
    }
    return this.act[L - 1]!;
  }
}
