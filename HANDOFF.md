# Hanoi City OS — Local full-stack handoff

This is the current implementation entry point. The project is a local full-stack prototype, not a finished production City OS and not evidence that phases P0–P13 are complete. Architecture decision: `docs/project-guide/DECISIONS.md` (DEC-003).

## Run locally

Prerequisites: Node.js 24+; Python 3.10+; MongoDB reachable at the `MONGODB_URI` in `.env.example`. Docker is not used.

From the repository root:

```powershell
npm install
Copy-Item .env.example .env
npm run dev
```

Open `http://127.0.0.1:5173`. The launcher starts three local processes: Vite (`5173`), Express (`4000`), and the Python simulator on a dynamically allocated loopback port (to avoid colliding with an existing standalone prototype on `8000`). Stop all three with Ctrl+C. MongoDB must already be running. Do not commit `.env`; configure `MONGODB_URI` and `ALLOWED_ORIGINS` there for local use. Running `python backend/python/server.py` standalone still defaults to `127.0.0.1:8000`.

To create the first admin, set `ADMIN_EMAIL` and a strong `ADMIN_PASSWORD` in the current PowerShell session, then run:

```powershell
npm run db:seed-admin
```

The public registration flow assigns `analyst`; it never accepts a client-selected role. Admin seeding is explicit and does not create/change roles on ordinary registration.

## Validation

From the project directory:

```powershell
npm run build
npm test
cd backend/python
python -m unittest tests.test_auth_database tests.test_simulator tests.test_hydrology tests.test_impact tests.test_server tests.test_source_inventory tests.test_internal_simulator -v
```

`npm test` requires a reachable MongoDB and uses an isolated random database whose name ends in `_test`. The integration test drops only that generated database. It does not clean or reset the configured application database.

## Application map

| Path | Responsibility |
|---|---|
| `frontend/web/src/App.tsx` | React Router screens and protected/admin-only routes |
| `frontend/web/src/auth/AuthContext.tsx` | Login/session state in React Context |
| `frontend/web/src/api/api.ts` | Redux Toolkit Query endpoints/cache |
| `frontend/web/src/pages/` | Login/register, dashboard, network/basin, scenarios/editor/detail, runs/detail, admin |
| `frontend/web/src/styles.css` | Responsive application shell, forms and tables |
| `backend/api/src/index.ts` | Express bootstrap and MongoDB startup |
| `backend/api/src/routes/` | Versioned REST routes |
| `backend/api/src/middleware/` | Session auth, CSRF, RBAC, rate limiting, problem+json errors |
| `backend/api/src/models/` | Mongoose collections and ObjectId relations |
| `backend/api/src/services/simulatorClient.ts` | Authenticated loopback bridge to Python |
| `backend/python/server.py` | Existing simulation engine plus authenticated internal endpoints |
| `backend/python/tests/` | Python model/legacy HTTP tests and simulator bridge tests |
| `backend/api/test/api.integration.test.ts` | Mongo-backed auth, RBAC, relationship, ownership, replay and REST tests |

MongoDB models: `User 1—* AuthSession`, `User 1—* Scenario`, `User 1—* SimulationRun`, `Scenario 1—* SimulationRun`, and `User 1—* AuditEvent`. Passwords use bcrypt; session tokens are opaque, stored as SHA-256 hashes, and expire using a MongoDB TTL index. Session persistence is MongoDB-backed; Redis is not integrated. API/error/method details: `docs/API.md`.

## Simulation and data boundaries

The Python engine remains the computational source for CTM traffic, SCS-CN runoff, Flood-lite, IDF alternating-block rain, pump hysteresis, optional flood-to-traffic impact, deterministic replay, and run comparison. Express calls it using a process-local random token on loopback; the launcher starts Python with `HCOS_SIMULATOR_ONLY=true`, hiding legacy public routes. Keep this token server-side; never expose it through Vite's `VITE_*` variables.

The SPA provides login/registration, dashboard, network/basin, scenario management and editing, simulation history/detail/replay/compare, and admin user/audit screens. Scenarios accept traffic demand/seed/duration, closed link, demand reduction, uniform/IDF rainfall, Curve Number, pumps, and optional flood-to-traffic coupling. Unavailable simulator or database services produce explicit errors rather than success-shaped mock results.

All shipped network/catchment inputs and non-verified model parameters are synthetic or placeholders. Read both `docs/project-guide/MATH_AND_PHYSICS.md` and `docs/project-guide/02_MATH_AND_PHYSICS.md` before changing formulas/units. Do not call parameters calibrated, data real, flood depth street-level, impact mapping geographic, or any result operationally validated. The previous prototype's local OBJ/STL viewer is not yet a screen in the new SPA.

The old Python/SQLite prototype remains available when running `python backend/python/server.py` by itself; that standalone mode is not the new app's web/API deployment path. Running `npm run dev` activates simulator-only mode instead.

## Known gaps

- Not all phases P0–P13, City OS microservices, WebSocket, real-data integrations or deployment work are implemented.
- Redis, production TLS/reverse proxy, schema migration and backup/restore processes, email verification/password reset, and production security operations are not included.
- Mesh viewer, map/geospatial model, calibration, validated Hanoi datasets, and operational decision support are not part of the current Vite UI.
- Treat the application as local development software; do not expose it to untrusted networks or use its outputs for real-world operations.
