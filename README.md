# BloomClock

**BloomClock — Experiential Intelligence for Predictive Bloom Dynamics** is an AI-powered experience-memory and decision-support platform. It organizes batch-level observations and outcomes, retrieves relevant historical narratives, and ranks batch-stage compatibility against a target date. Its botanical visual identity reflects the subject matter; the product is a premium analytical software platform.

## Workspaces

BloomClock stores each registered user's batches, observations, event scenarios, and outcomes in an isolated SQLite workspace. Explainable comparisons use structured records and clearly state evidence limits.

## How it works

1. Create a batch record with its arrival date, quantity, initial maturity, source, and environmental or handling parameters.
2. Record dated observations to build a batch lifecycle timeline.
3. Configure a target scenario with a variety, date, required stage, and quantity.
4. Evaluate candidate batches using only the signed-in user's inventory and recorded outcomes.
5. Record the observed outcome in the user's SQLite workspace.

Scores are compatibility points for sorting options. They are not probabilities, opening-time forecasts, or scientifically validated predictions. With no qualifying history, batches can still be ranked by stage fit and the interface reports insufficient historical evidence.

## Features

- Batch data repository with search, current stage, quantity, source, and handling details.
- Dated bloom observations and a per-batch observation and outcome history.
- Target scenario configuration with variety, target date, required stage, and quantity.
- Explainable recommendation factors, excluded-batch reasons, and evidence limitations.
- Outcome recording that reduces the selected batch's available quantity.
- Hindsight integration retained in the backend but disabled for public accounts until per-user memory isolation is implemented.
- Synthetic demo data that is marked in SQLite and in the interface.
- Standalone `/api/plans` endpoint for an explicitly unvalidated conditioning-day heuristic.

## Technology

| Area | Technology |
| --- | --- |
| Frontend | React, Vite, JavaScript, Lucide icons |
| API | Python, FastAPI, Pydantic |
| Structured storage | SQLite |
| Narrative memory | Hindsight Cloud Python SDK (`hindsight-client`) |
| Tests | Python `unittest`, FastAPI `TestClient` |

## Architecture

```mermaid
flowchart LR
  Operator[Research or operations user] --> UI[React and Vite]
  UI -->|/api requests| API[FastAPI]
  API --> DB[(SQLite\n_batches, observations, events, outcomes)]
  API --> Matcher[Batch compatibility matcher]
  Matcher -->|stage fit + linked outcomes| API
  API -. disabled pending tenant isolation .-> H[Hindsight Cloud]
  API -->|records, scores, evidence, limitations| UI
```

See [docs/architecture.md](docs/architecture.md) for the record relationships, endpoints, and evidence flow.

## Hindsight integration

The Hindsight SDK adapter remains in the repository, but the public API disables shared-bank retain, recall, and reflect operations. A single shared Hindsight bank cannot provide the per-user isolation required for public accounts. SQLite is the source of truth; recommendations currently use only the authenticated user's structured records.

Do not configure a Hindsight key in the public deployment until a verified per-user bank or metadata-filter isolation strategy is implemented. Memory routes report `disabled_for_multi_user_isolation`; no user's private experience is sent to the shared bank.

## Database design

The SQLite database is created at `backend/bloomclock.db` by default. Set `BLOOMCLOCK_DB_PATH` to use another file.

| Table | Stores | Relationships |
| --- | --- | --- |
| `batches` | Flower, cultivar, supplier, arrival date, quantity, stages, notes, synthetic/history flags | Parent of observations and optional outcome links |
| `observations` | Batch ID, observation date, bloom stage, notes | `batch_id` references `batches.id` |
| `events` | Target-scenario name, variety, target date, required stage, quantity | Parent of outcomes (legacy table and API naming retained) |
| `outcomes` | Scenario ID, optional batch ID, recorded date, actual stage, units used, notes | References `events.id`; optional `batch_id` references `batches.id` |
| `seed_memory_records` | Idempotency markers for synthetic Hindsight seeding | Used by the seed script |

Dates are stored as ISO calendar dates (`YYYY-MM-DD`). Quantities and final outcomes are read from structured records rather than inferred from narrative text.

## Recommendation algorithm

Implemented in [`backend/app/algorithms/batch_matcher.py`](backend/app/algorithms/batch_matcher.py):

1. Reject incomplete target inputs and exclude batches with missing fields, a mismatched variety, no remaining stems, insufficient quantity, or a historical-only record.
2. Calculate current-stage fit from an ordinal stage map.
3. Public recommendations currently rank by current-stage fit; Hindsight-linked historical similarity is disabled until private memory isolation is verified.
4. Results state evidence limitations and do not claim biological forecasts.
5. Return compatibility factors, linked supporting batch IDs, exclusions, and a human-approval requirement.

The target date is retained as structured scenario data and included in the memory query; the matcher does not estimate opening duration from it. These rules have no scientific validation or accuracy claim.

## Installation and configuration

The following commands are for PowerShell from the repository root. Python 3.11+ and Node.js/npm are recommended.

```powershell
py -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
npm --prefix frontend ci
if (!(Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
```

The root [`.env.example`](.env.example) lists supported local settings without credentials. Never read, commit, or expose actual secret values. Public deployment currently needs no Hindsight credentials.

### Environment variables

| Variable | Used by | Default / purpose |
| --- | --- | --- |
| `BLOOMCLOCK_DB_PATH` | Backend | `backend/bloomclock.db`; optional SQLite file path |
| `FRONTEND_ORIGINS` | Backend | `https://bloomclock.vercel.app,http://localhost:5173,http://127.0.0.1:5173`; comma-separated exact origins |
| `FRONTEND_ORIGIN` | Backend | Optional additional CORS origin |
| `VITE_API_BASE_URL` | Frontend | `/api`; retain same-origin routing through the Vercel rewrite |
| `VITE_BACKEND_ORIGIN` | Vite dev server | `http://localhost:8000`; proxy target for `/api` and `/health` |

## Run the backend and frontend

Start the API in terminal 1 from the repository root:

```powershell
backend/.venv/Scripts/python.exe -m uvicorn app.main:app --reload --app-dir backend --host 127.0.0.1 --port 8000
```

Start Vite in terminal 2:

```powershell
cd frontend
npm run dev
```

Open `http://localhost:5173`. API health is at `http://127.0.0.1:8000/health`; interactive API docs are at `http://127.0.0.1:8000/docs`.

## Manual production deployment

### Render API

The root [`render.yaml`](render.yaml) defines the FastAPI web service, its startup command, health check, and a 1 GB persistent disk mounted at `/var/data`. Deploy it as a Render Blueprint, or configure the same settings manually:

| Setting | Value |
| --- | --- |
| Root directory | `backend` |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health check path | `/health` |
| Persistent disk mount | `/var/data` (1 GB; paid Render plan required) |
| `BLOOMCLOCK_DB_PATH` | `/var/data/bloomclock.db` |

Set Render's `FRONTEND_ORIGINS` to `https://bloomclock.vercel.app,http://localhost:5173,http://127.0.0.1:5173` (plus any exact custom production domain, comma-separated and without trailing slashes). Add a Vercel preview URL only by its exact origin; do not allow all `*.vercel.app` hosts. `COOKIE_SECURE=true` is set by the Blueprint; leave `COOKIE_DOMAIN` unset so the HttpOnly cookie remains host-only through Vercel's same-origin `/api` rewrite. CORS, authentication Origin checks, and CSRF checks use the same exact-origin allowlist. Do not configure Hindsight credentials for public accounts: its shared-bank integration is disabled at the API until per-user memory isolation is implemented and verified. Any previously exposed Hindsight key must be rotated and must not be reused.

The persistent disk keeps SQLite records through service restarts and redeploys. This single-instance SQLite setup is not suitable for horizontal scaling; arrange backups and migrate to PostgreSQL before scaling. Additive migrations preserve prior records, which remain unassigned and invisible to accounts until an explicit reviewed ownership-assignment process exists.

### Vercel frontend

Create a Vercel project from this repository with **Root Directory** `frontend`, **Framework Preset** `Vite`, **Build Command** `npm run build`, and **Output Directory** `dist`. Set this build-time environment variable:

| Variable | Value |
| --- | --- |
| `VITE_API_BASE_URL` | `/api` (default; keep same-origin requests through the Vercel rewrite) |

The checked-in `frontend/vercel.json` forwards `/api/*` to `https://bloomclock-76ah.onrender.com/api/*`. Keep the Render service name/hostname aligned with this rewrite; if the Render hostname changes, update the rewrite and redeploy Vercel. Add the exact Vercel production origin (and any custom production domain) to Render's `FRONTEND_ORIGINS`. This same-origin route keeps the secure HttpOnly session cookie first-party.

BloomClock now requires registration/login for all workflow and planning APIs. Passwords use scrypt hashes; opaque session tokens are stored hashed, delivered in HttpOnly cookies, and protected by CSRF checks. “Keep me logged in” is enabled by default for a 90-day persistent cookie; active sessions renew their 90-day expiry when 30 days or less remain. Unchecked sessions use a browser-session cookie and a 24-hour server-side expiry, renewed while active. Registration also starts a persistent session. The session table migration is additive and preserves existing users and sessions. Registration is open and email verification/password recovery are not implemented because no mail provider is configured. Users should use a unique password and contact an operator for account recovery. Existing SQLite records with no owner remain preserved but are not exposed to new accounts. The Hindsight endpoints report a safe disabled state until memory is separated per user.

## Demo workflow

Register or log in → create a batch record → add an observation → configure a target scenario → compare candidate batches → record the observed outcome. Experiential Memory is safely disabled for multi-user accounts pending tenant isolation.

For a presenter-friendly walkthrough, see [docs/demo-script.md](docs/demo-script.md).

## Synthetic data disclaimer

`backend/data/synthetic_seed.json` contains fictional demonstration records, not observational research. The records are marked synthetic and historical; the seeder does not load them automatically. Run `backend/seed_synthetic_data.py` from `backend/` to insert the records into SQLite and, when Hindsight is configured, retain clearly labelled synthetic narratives. These examples must not be represented as real operational experience or scientific evidence.

```powershell
Push-Location backend
.\.venv\Scripts\python.exe seed_synthetic_data.py
Pop-Location
```

The seeder writes SQLite first and then attempts Hindsight retention. If Hindsight is unavailable, the local synthetic rows remain and the command reports that retention failed; retry it after fixing the memory configuration.

## Known limitations

- Email verification and password recovery are not implemented; no mail provider is configured.
- Hindsight operations are disabled for user data until per-user isolation is verified.
- SQLite is a single-instance deployment choice and is not appropriate for horizontal scaling.
- The ranking is deterministic and evidence-limited; it does not predict opening time or guarantee event readiness.
- The standalone conditioning-day endpoint uses fixed unvalidated heuristics and is not part of the main recommendation ranking.
- The interface has no screenshot assets checked into the repository yet.
- Live Hindsight integration tests require a reachable test bank and write uniquely marked QA memories.

## Screenshots

No application screenshots are currently included. Add reviewed screenshots here when they are available; do not use synthetic demo data in a way that could be mistaken for observed records.

## Future improvements

- Add verified horticultural datasets and a documented evaluation before considering predictive claims.
- Implement and verify per-user Hindsight memory isolation.
- Add automated browser tests for responsive layouts and the complete React workflow.
- Improve accessibility review and support for richer event allocation workflows.

## Contributors and roles

The Git history identifies **Nagasrikarm** as the initial commit author. The repository does not document a team roster or separate design, research, QA, or implementation role assignments, so no additional roles are attributed here. Add verified contributors and their actual roles before publication if there are other team members.

## Tests

```powershell
Push-Location backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
Pop-Location
npm --prefix frontend run build
```

See [docs/qa-checklist.md](docs/qa-checklist.md) for manual testing. Live Hindsight checks are opt-in and documented in [backend/README.md](backend/README.md).
