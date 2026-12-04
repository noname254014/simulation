---
name: hanoi-city-os
description: Use when modifying, testing, explaining, or extending the Hanoi City OS repository, including its Express/Mongoose API, Vite/React UI, authentication/RBAC, and Python traffic or flood simulations.
compatibility: Agent Skills-compatible coding agents; Node.js 24+, Python 3.10+, and local MongoDB are needed to run the full application.
---

# Hanoi City OS project skill

Use this skill for work in this repository. It captures project-specific architecture and safety constraints; follow the user's current request and the repository's `AGENTS.md`.

## Understand the project first

1. Read `README.md` and `HANDOFF.md`.
2. Read `docs/project-guide/DECISIONS.md` and `docs/project-guide/STATUS.md`.
3. Before changing model formulas, dimensions, units, or parameter ranges, read both `docs/project-guide/MATH_AND_PHYSICS.md` and `docs/project-guide/02_MATH_AND_PHYSICS.md`.
4. Inspect the relevant implementation and tests before editing; preserve unrelated staged and unstaged work.

## Architecture map

- `apps/web/`: Vite + React + TypeScript, React Router, login state in `AuthContext`, and Redux Toolkit Query for server data.
- `services/api/`: Express 5 REST API, Mongoose models, auth/session services, CSRF/RBAC/rate-limit middleware, and problem+json error handling.
- `server.py`, `simulator.py`, `hydrology.py`, `impact.py`: Python engine for CTM, SCS-CN, Flood-lite, IDF alternating-block rain, pump hysteresis, optional flood-to-traffic impact, deterministic replay, and comparisons.
- `docs/API.md`: API methods, roles, collection relationships, and service boundary.

MongoDB stores `User`, `AuthSession`, `Scenario`, `SimulationRun`, and `AuditEvent` records. Sessions use opaque tokens, persist only token hashes, and expire through a MongoDB TTL index. Redis is not currently used.

## Work safely

- Keep changes surgical and follow existing types, helpers, naming, and REST conventions.
- Keep authorization and ownership checks on the server. Mutating browser requests must continue to satisfy same-origin CSRF checks.
- Keep simulator credentials server-side on loopback; never add them to frontend environment variables or browser code.
- Do not add Docker. Do not claim Redis integration, production readiness, or completion of City OS phases P0–P13.
- Treat bundled traffic/catchment inputs and non-verified model parameters as synthetic or U/placeholder. Do not claim they are calibrated to Hanoi, geographically coupled, or safe for real-world operations.
- Do not publish `.env`, databases, credentials, or model assets without redistribution rights. The 236 MB OBJ terrain asset is intentionally excluded from Git.
- The new SPA does not yet include the older local OBJ/STL viewer; do not imply otherwise.

## Validate changes

Run the smallest relevant test. Full validation from the repository root:

```powershell
npm run build
npm test
python -m unittest tests.test_auth_database tests.test_simulator tests.test_hydrology tests.test_impact tests.test_server tests.test_source_inventory tests.test_internal_simulator -v
```

The API integration test requires MongoDB and uses only a generated database named with a `_test` suffix. Never drop or reset the application database. For UI/auth changes, also verify the relevant route and deep-link behavior; for layout changes, check narrow and desktop viewports.

## Report accurately

State which files and behavior changed, list commands and observed results, and name remaining gaps. Preserve the warning that this is a local synthetic-data prototype, not an operational city system.
