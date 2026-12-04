# Agent instructions

## Project scope

This repository contains the Hanoi City OS local full-stack prototype. It is an Express/Mongoose REST API, a Vite/React SPA, and a Python simulation engine. Do not treat this as a production system or claim completion of the City OS P0–P13 phases.

Before changing behavior, read `README.md`, `HANDOFF.md`, `docs/project-guide/DECISIONS.md`, `docs/project-guide/STATUS.md`, and the relevant model/API documents under `docs/`.

## Architecture

- `apps/web`: Vite, React Router, TypeScript, AuthContext, Redux Toolkit Query.
- `services/api`: Express 5, TypeScript, Mongoose, REST routes, auth, RBAC, and error middleware.
- `server.py`, `simulator.py`, `hydrology.py`, `impact.py`: local Python simulation and authenticated loopback endpoints.
- MongoDB collections and relationships are documented in `docs/API.md`; do not add collections or alter auth semantics without updating tests and docs.
- Do not add Docker. Redis is not configured; MongoDB persists auth sessions with a TTL index.
- The simulator bridge token is server-only. Never expose it via Vite `VITE_*` variables, client bundles, logs, or committed files.

## Model and data safety

Read `docs/project-guide/MATH_AND_PHYSICS.md` and `docs/project-guide/02_MATH_AND_PHYSICS.md` before changing formulas, dimensions, parameter ranges, or units. Preserve explicit U/placeholder status. All shipped traffic/catchment inputs and non-verified model parameters are synthetic; never claim calibration, real Hanoi observations, geographic coupling, or operational validity without evidence.

Do not publish `.env`, local databases, credentials, or model assets without redistribution rights. The 236 MB OBJ terrain asset is intentionally excluded from Git; do not re-add it. The bundled STL may only be retained/distributed where project redistribution rights are confirmed.

## Implementation and validation

- Make small, scoped changes and follow existing TypeScript/Python patterns.
- Use the REST method appropriate to the operation, preserve same-origin protection for mutations, and return explicit problem responses on failures.
- Keep authorization and resource ownership checks server-side.
- Run the smallest relevant test after changes. For full validation use:

  ```powershell
  npm run build
  npm test
  python -m unittest tests.test_auth_database tests.test_simulator tests.test_hydrology tests.test_impact tests.test_server tests.test_source_inventory tests.test_internal_simulator -v
  ```

- `npm test` requires local MongoDB and creates/drops only a random `_test` database.
- Review `git status --short`, `git diff`, and `git diff --check` before committing. Never reset, clean, force-push, or rewrite shared history unless the user explicitly authorizes it.

## Project skill

For tasks involving this application, load `.agents/skills/hanoi-city-os/SKILL.md` when the agent supports the Agent Skills format. That skill is first-party project guidance; other bundled third-party skill collections are intentionally not included.
