"""Write the reference solution used by tools/flood_numerics_test.ts.

The case is solved with the Python reference solver (simulation-core/urban_flood2d.py, local inertial): a 0.4 m mound on still water (1.2 m
level) over an uneven, closed 24 x 16 grid (dx = 10 m, Manning n = 0.06, no rain, no drains), followed for 120 s.  Every cell stays wet and the
flow subcritical, so the two solvers should agree closely.  (At wetting fronts they differ by design: the TypeScript solver limits the Froude
number to 0.8 and uses a 2 mm face-depth threshold, the Python solver does not limit it and uses 1 mm.)  Both use the same scheme family but were
written independently, so agreement is a code-verification check, not a validation against observations.

    python3 tools/make_flood_reference.py
"""

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "simulation-core"))

from urban_flood2d import simulate_urban_flood_2d  # noqa: E402

NX, NY, DX, T_END, MANNING = 24, 16, 10.0, 120.0, 0.06
CFL = 0.25  # time step of about 0.5 s, the step the TypeScript solver uses, so that the two time discretisations match

bed = [round(0.35 * math.sin(i / 2.5) * math.cos(j / 3.0) + 0.03 * i, 6) for j in range(NY) for i in range(NX)]
depth0 = [round(1.2 - bed[j * NX + i] + 0.4 * math.exp(-((i - 6) ** 2 + (j - 8) ** 2) / 8.0), 6) for j in range(NY) for i in range(NX)]

result = simulate_urban_flood_2d(
    nx=NX, ny=NY, dx_m=DX, dy_m=DX, bed_elevation_m=bed, initial_depth_m=depth0, manning_n=MANNING,
    t_end_s=T_END, cfl=CFL, sample_every_steps=10_000,
)

out = {
    "source": "simulation-core/urban_flood2d.py, method local_inertial",
    "nx": NX, "ny": NY, "dx_m": DX, "t_end_s": T_END, "manning_n": MANNING, "cfl": CFL,
    "bed_m": bed, "initial_depth_m": depth0,
    "depth_m": [round(v, 6) for v in result["snapshots"][-1]["depths_m"]],
}
path = Path(__file__).resolve().parent / "fixtures" / "flood_reference_python.json"
path.write_text(json.dumps(out, separators=(",", ":")) + "\n", encoding="utf-8")
print(f"wrote {path} (steps: {result['snapshots'][-1]['step']}, depth {min(out['depth_m']):.3f}..{max(out['depth_m']):.3f} m, "
      f"max Froude {result.get('max_froude', result.get('max_froude_observed'))})")
