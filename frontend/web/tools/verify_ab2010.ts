/**
 * Checks physics/seismic.ts against OpenQuake's verification table of Akkar & Bommer (2010), strike-slip rows, PGA in g.
 * The table belongs to OpenQuake (AGPL-3.0), so it is downloaded when wanted and is not kept in this repository:
 *
 *   curl -O https://raw.githubusercontent.com/gem/oq-engine/master/openquake/hazardlib/tests/gsim/data/AKBO10/AK10_MEAN.csv
 *   npx tsx tools/verify_ab2010.ts AK10_MEAN.csv
 */
import { readFileSync } from "node:fs";
import { medianPgaG, type SiteClass } from "../src/lib/hanoiLive/physics/seismic";

const file = process.argv[2];
if (!file) {
  console.error("usage: npx tsx tools/verify_ab2010.ts <AK10_MEAN.csv>");
  process.exit(2);
}
const [header, ...rows] = readFileSync(file, "utf8").trim().split(/\r?\n/).map((l) => l.split(",").map((c) => c.trim()));
const col = (name: string): number => header!.indexOf(name);
const [iMag, iRake, iDist, iVs, iPga] = ["rup_mag", "rup_rake", "dist_rjb", "site_vs30", "pga"].map(col) as [number, number, number, number, number];
/** site classes of the regression: soft below 360 m/s, stiff below 750 m/s, rock above */
const site = (vs30: number): SiteClass => (vs30 < 360 ? "soft" : vs30 < 750 ? "stiff" : "rock");

let worst = 0;
let n = 0;
for (const r of rows) {
  if (Number(r[iRake]) !== 0) continue;
  const ours = medianPgaG(Number(r[iMag]), Number(r[iDist]), site(Number(r[iVs])));
  worst = Math.max(worst, Math.abs(ours / Number(r[iPga]) - 1));
  n++;
}
console.log(`${n} strike-slip reference values, largest relative difference ${(worst * 100).toFixed(3)} %`);
process.exit(n > 0 && worst < 0.001 ? 0 : 1);
