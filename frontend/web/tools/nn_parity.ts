/**
 * TypeScript <-> Python parity of the orchestrator network.
 *   npx tsx tools/nn_parity.ts write ../../simulation-core/tests/data/orchestrator_golden.json   (TS weights + inputs + outputs for pytest)
 *   npx tsx tools/nn_parity.ts check  /path/to/python_golden.json                               (Python golden file -> TS forward, max |diff| < 1e-9)
 */
import { readFileSync, writeFileSync } from "node:fs";
import { Mlp } from "../src/lib/hanoiLive/nn/mlp";
import { N_FEATURES } from "../src/lib/hanoiLive/nn/specs";
import { Rng } from "../src/lib/hanoiLive/rng";

const [cmd, file] = process.argv.slice(2);
if (!cmd || !file) throw new Error("usage: nn_parity.ts write|check <file>");
if (cmd === "write") {
  const r = new Rng(4242);
  const m = new Mlp();
  m.initGlorot(() => r.next());
  // non-zero biases so the test exercises them
  for (const b of m.b) for (let i = 0; i < b.length; i++) b[i] = r.range(-0.3, 0.3);
  const inputs = Array.from({ length: 12 }, () => Array.from({ length: N_FEATURES }, () => r.range(-1, 1.5)));
  const outputs = inputs.map((x) => Array.from(m.forward(x)));
  writeFileSync(file, JSON.stringify({ weights: m.toJSON({ purpose: "parity", writer: "typescript" }), inputs, outputs }));
  console.log(`wrote ${file}`);
} else {
  const g = JSON.parse(readFileSync(file, "utf8")) as { weights: Parameters<typeof Mlp.fromJSON>[0]; inputs: number[][]; outputs: number[][] };
  const m = Mlp.fromJSON(g.weights);
  let worst = 0;
  g.inputs.forEach((x, i) => {
    const y = m.forward(x);
    y.forEach((v, j) => (worst = Math.max(worst, Math.abs(v - g.outputs[i]![j]!))));
  });
  console.log(`max |ts - python| = ${worst.toExponential(2)}`);
  if (worst > 1e-9) process.exit(1);
}
