# Hanoi City OS — Local full-stack handoff

This is the current implementation entry point. The project is a local full-stack prototype, not a finished production City OS and not evidence that phases P0–P13 are complete. Architecture decision: `docs/project-guide/DECISIONS.md` (DEC-003).

## Run locally

Prerequisites: Node.js 24+; Python 3.10+; MongoDB reachable at the `MONGODB_URI` in `.env`. Docker is not used.

From the repository root:

```powershell
npm install
Copy-Item .env.example .env
npm run dev
```

Open `http://127.0.0.1:5173`. The launcher starts three local processes: Vite (`5173`), Express (`4000`), and the Python simulator on a dynamically allocated loopback port. Stop all three with Ctrl+C. MongoDB must already be running. Do not commit `.env`; configure `MONGODB_URI` and `ALLOWED_ORIGINS` there for local use. Full env/ops notes: `docs/OPERATIONS.md`.

To create the first admin, set `ADMIN_EMAIL` and a strong `ADMIN_PASSWORD` in the current PowerShell session, then run:

```powershell
npm run db:seed-admin
```

The public registration flow assigns `analyst`; it never accepts a client-selected role.

## Validation

```powershell
npm run build
npm run typecheck
npm test
cd backend/python
python -m unittest discover -s tests -p "test_*.py"
```

`npm test` requires a reachable MongoDB and uses an isolated random database whose name ends in `_test`; it drops only that generated database. The Python suite currently has ~318 tests covering auth, simulator, hydrology, impact, internal API, source inventory, and all math-module batches (see `docs/PROGRESS.md` for the module map).

## Application map

| Path | Responsibility |
|---|---|
| `frontend/web/src/App.tsx` | React Router screens and protected/admin-only routes |
| `frontend/web/src/auth/AuthContext.tsx` | Login/session state in React Context |
| `frontend/web/src/api/api.ts` + `types.ts` | RTK Query endpoints/cache and API types |
| `frontend/web/src/pages/` | Login/register, dashboard, network/basin, scenarios (list/editor/detail), runs (list/detail/replay/compare), analysis (52 modules), globe3d Cesium viewer, admin |
| `frontend/web/src/components/AppShell.tsx` + `Ui.tsx` | App shell (sidebar/topbar), shared UI primitives |
| `frontend/web/src/lib/animate.ts` | anime.js motion helpers (reduced-motion aware) |
| `frontend/web/src/styles.css` | Dark "mission control" theme, all screens |
| `backend/api/src/index.ts` / `app.ts` | Express bootstrap, MongoDB startup, SPA static serving |
| `backend/api/src/routes/` | Versioned REST routes incl. `analysisRoutes.ts` (module whitelist) |
| `backend/api/src/middleware/` | Session auth, CSRF, request-id/access-log, no-store, CORS allowlist, JSON content-type, problem+json rate limiters, RBAC, problem+json errors |
| `backend/api/src/models/` | Mongoose collections and ObjectId relations |
| `backend/api/src/services/simulatorClient.ts` | Authenticated loopback bridge to Python |
| `backend/api/src/ws.ts` + `lib/events.ts` + `lib/redis.ts` | WebSocket `/ws` hub (origin check, heartbeat, per-owner/admin event visibility), optional Redis fan-out |
| `backend/python/server.py` | Simulation engine + authenticated `/internal/v1/*` endpoints (incl. `/internal/v1/analysis`, `/internal/v1/assets/hanoi-terrain.stl`) |
| `backend/python/*.py` (non-server) | Engine + ~30 math/physics analysis modules |
| `backend/python/tests/` | Python model/bridge/analysis tests |
| `backend/api/test/api.integration.test.ts` | Mongo-backed auth, RBAC, relationship, ownership, replay, REST tests |

MongoDB models: `User 1—* AuthSession`, `User 1—* Scenario`, `User 1—* SimulationRun`, `Scenario 1—* SimulationRun`, and `User 1—* AuditEvent`. Passwords use bcrypt; session tokens are opaque, stored as SHA-256 hashes, and expire using a MongoDB TTL index. Session persistence is MongoDB-backed; Redis is optional (WS fan-out only). API/error/method details: `docs/API.md`.

## Simulation and data boundaries

The Python engine is the computational source for CTM traffic, SCS-CN runoff, Flood-lite, IDF alternating-block rain, pump hysteresis, optional flood-to-traffic impact, multirate-coupled runs, and ~33 analysis modules (see `docs/PROGRESS.md`). Express calls it using a process-local random token on loopback; the launcher starts Python with `HCOS_SIMULATOR_ONLY=true`. Keep this token server-side; never expose it through Vite's `VITE_*` variables.

The SPA provides login/registration, dashboard, network/basin, scenario management and editing, simulation history/detail/replay/compare, the analysis module runner, the 3-D illustrative viewer, and admin screens. Unavailable simulator or database services produce explicit errors rather than success-shaped mock results.

All shipped network/catchment inputs and non-verified model parameters are synthetic or placeholders. Read both `docs/project-guide/MATH_AND_PHYSICS.md` and `docs/project-guide/02_MATH_AND_PHYSICS.md` before changing formulas/units. Do not call parameters calibrated, data real, flood depth street-level, impact mapping geographic, or any result operationally validated.

The `/globe3d` viewer is now **CesiumJS** (`src/pages/CityGlobePage.tsx`, route unchanged): real OSM raster basemap via `UrlTemplateImageryProvider` (no ion token; needs internet for tiles), simulation layers as Cesium entities mapped by lat/lon from `viewer_map.json` — link polylines colored per-minute by `link_speeds_kmh`, basin cells as depth heatmap rectangles from `depths_m`, vehicles as heading polylines kinematically advanced at simulated speeds (chain via `from_node`/`to_node`), rain as a translucent overlay from `rainfall_depth_mm`. Cesium static assets are served at `/cesium` by a small custom vite plugin (`vite.config.ts`, dev middleware + `dist/cesium` copy on build); `window.CESIUM_BASE_URL` set in `index.html`. three.js was removed. Corridor geometry is still synthetic/U — not real Hanoi roads; ellipsoid only, no 3-D terrain. Run output now also carries `link_series` (per-link per-minute telemetry: density, congestion_ratio, congested_length_m, flow, capacity/speed_factor, closed) inside `baseline`/`alternative` — ported from the old `simulation/` tree together with the API-hardening middleware suite (batch-21).

The old Python/SQLite prototype remains available when running `python backend/python/server.py` standalone; that mode is not the new app's web/API deployment path.

## Known gaps

- Not all phases P0–P13, City OS microservices, production hardening or deployment work are implemented.
- TLS/reverse proxy, schema migration and backup automation, email verification/password reset, and production security operations are not included (see `docs/OPERATIONS.md` §9).
- Several spec sections remain reduced-scope (see `docs/PROGRESS.md` for the honest per-section status).
- Treat the application as local development software; do not expose it to untrusted networks or use its outputs for real-world operations.
