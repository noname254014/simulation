# Hanoi City OS

Local full-stack prototype for reproducible synthetic traffic and flood simulation.

## Run locally

Requirements: Node.js 24+, Python 3.10+, and a local MongoDB instance.

```powershell
npm install
Copy-Item .env.example .env
npm run dev
```

Open `http://127.0.0.1:5173`. Configure `MONGODB_URI` and `ALLOWED_ORIGINS` in `.env`. Never commit `.env` or credentials. Docker is not used. See [HANDOFF.md](HANDOFF.md) for admin seeding, tests, and architecture; see [docs/API.md](docs/API.md) for API routes.

## AI agent skill

The project skill is in [`.agents/skills/hanoi-city-os/SKILL.md`](.agents/skills/hanoi-city-os/SKILL.md), following the open Agent Skills directory and `SKILL.md` format. It can be used by agents that support that standard; not every AI client automatically loads repository skills.

## Scope and limitations

This is not a production City OS and does not claim that P0–P13 are complete. The bundled traffic network, catchment, and unverified parameters are synthetic; do not use outputs for real-world operations. Read [MATH_AND_PHYSICS.md](docs/project-guide/MATH_AND_PHYSICS.md) and [02_MATH_AND_PHYSICS.md](docs/project-guide/02_MATH_AND_PHYSICS.md) before changing model formulas or units.

The optional 236 MB OBJ terrain mesh is not tracked because it exceeds GitHub's 100 MB file limit. The STL terrain asset is also excluded until its redistribution rights are confirmed. Only publish model assets for which the project has redistribution rights.