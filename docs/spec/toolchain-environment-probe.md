# P0-DEV-01 — Toolchain environment probe

**Observed:** 2026-12-04

**State:** Partial environment evidence only. This is not an EV entry and does not complete P0-DEV-01, P0, or any gate. The designated decisions/evidence document (`14_DECISIONS_AND_ASSUMPTIONS.md`) and the target lock/configuration files are not present in this workspace.

## Commands and observations

The probe checked command availability with PowerShell `Get-Command` and read versions only for installed tools:

| Tool | Probe | Observed | Target / interpretation |
|---|---|---|---|
| Node.js | `node --version` | `v26.2.0` | **Mismatch.** `03_TECHNICAL_SPECS.md` §1.2 targets Node 24.x. Do not treat this host runtime as target-compliant. |
| npm | `npm --version` | `11.13.0` | Observed alongside Node 26.2.0, not the pinned Node 24.x runtime; target npm version remains unverified. |
| Python | `python --version` | `Python 3.14.5` | Observed runtime is on the target 3.14.x line. The selected patch pin remains open; this observation does not establish that it is the latest approved patch. |
| uv | `uv --version` | `uv 0.13.1 (62faed335 2026-10-13 x86_64-pc-windows-msvc)` | Installed host version observed; the target specification marks the uv pin **U**. No target pin is inferred. |
| Docker Engine | `Get-Command docker`; `docker --version`; `docker info` | `docker=NOT_FOUND` | Unavailable. Engine version, daemon health, and image digests cannot be observed. |
| Docker Compose | `Get-Command docker-compose`; `docker compose version` | `docker-compose=NOT_FOUND`; Docker CLI is also absent | Unavailable. Compose version and required feature support cannot be observed. |
| MySQL CLI | `Get-Command mysql`; `mysql --version` | `mysql=NOT_FOUND` | No local CLI observation. Target image line in the specification is MySQL 8.4.x; no runtime/container is verified. |
| MongoDB CLI | `Get-Command mongod`; `mongod --version` | `mongod=NOT_FOUND` | No local CLI observation. Target image line in the specification is MongoDB 8.0.x; no runtime/container is verified. |
| Redis CLI/server | `Get-Command redis-server`; `redis-server --version` | `redis-server=NOT_FOUND` | No local CLI observation. Target image line in the specification is Redis 8.10.x; no runtime/container or license decision is verified. |

Availability probe command:

```powershell
$tools = 'docker','docker-compose','node','npm','python','uv','mysql','mongod','redis-server'
foreach ($tool in $tools) {
  $command = Get-Command $tool -ErrorAction SilentlyContinue
  if ($null -eq $command) { "$tool=NOT_FOUND" } else { "$tool=$($command.Source)" }
}
```

Version commands run:

```powershell
node --version
npm --version
python --version
uv --version
```

Docker and database version commands were not run because their commands were not found. In particular, `docker --version` would not have been sufficient to establish daemon readiness; `docker info` is required by the runtime-validation procedure.

## Outstanding acceptance work

- Select/install the target Node 24.x toolchain and record the npm version paired with it; do not silently substitute the host's Node 26.x.
- Select the approved exact Python 3.14 patch and uv pin according to `03_TECHNICAL_SPECS.md` and record their source evidence.
- Restore a working Docker Engine/Compose installation, verify `docker info`, record exact versions, and test required Compose features.
- Pull/inspect the approved MySQL 8.4.x, MongoDB 8.0.x, and Redis 8.10.x images to capture immutable digests; resolve the Redis/Valkey license decision before choosing the image.
- Record approved pins and EV identifiers in the canonical toolchain/evidence files once the missing decisions document and P0-DEV-03 scaffold exist.

No packages, images, databases, or external datasets were installed or downloaded during this probe. No version pin was added and no acceptance gate is claimed.
