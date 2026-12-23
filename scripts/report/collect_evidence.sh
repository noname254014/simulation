#!/usr/bin/env bash
# Runs every verification of the Live City project and stores the raw output under docs/report/evidence/ (read by build_report.py).
#   bash scripts/report/collect_evidence.sh [quick]      # "quick" skips the slow items (full pytest, UI smoke, wind sweep)
set -u
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
EV="$ROOT/docs/report/evidence"
mkdir -p "$EV"
BIN="$ROOT/node_modules/.bin"
cd "$ROOT/frontend/web"
run() { # name, command...
  local name="$1"; shift
  { echo "\$ $*"; "$@" 2>&1; echo "[exit code $?]"; } > "$EV/$name.txt"
  echo "$name: $(tail -n 1 "$EV/$name.txt")"
}
run tsc_app "$BIN/tsc" -p tsconfig.app.json --noEmit
run tsc_node "$BIN/tsc" -p tsconfig.node.json --noEmit
run vite_build "$BIN/vite" build
for t in env_test storm_test live_bench traffic_smoke scn_test ai_test nn_test; do
  run "$t" "$BIN/tsx" "tools/$t.ts"
done
run nn_parity python3 "$ROOT/simulation-core/neural_orchestrator.py" golden --out /tmp/orchestrator_golden_py.json
{ echo "\$ tsx tools/nn_parity.ts check /tmp/orchestrator_golden_py.json  (Python-written vectors evaluated by the TypeScript MLP)"; "$BIN/tsx" tools/nn_parity.ts check /tmp/orchestrator_golden_py.json 2>&1; echo "[exit code $?]"; } >> "$EV/nn_parity.txt"
echo "nn_parity: $(tail -n 1 "$EV/nn_parity.txt")"
cd "$ROOT/simulation-core"
run pytest_neural python3 -m pytest tests/test_neural_orchestrator.py -q -p no:cacheprovider
if [ "${1:-}" != "quick" ]; then
  run pytest_all python3 -m pytest tests -q -p no:cacheprovider
  cd "$ROOT/frontend/web"
  run wind_sweep "$BIN/tsx" tools/wind_sweep.ts 18 22 25 27 30
fi
echo "evidence written to $EV"
