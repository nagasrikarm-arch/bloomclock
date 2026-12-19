# BloomClock

**BloomClock — Experiential Intelligence for Predictive Bloom Dynamics** is an AI-powered experience-memory and decision-support platform. It organizes batch-level observations and outcomes, retrieves relevant historical narratives, and ranks batch-stage compatibility against a target date. Its botanical visual identity reflects the subject matter; the product is a premium analytical software platform.

## The problem

Batch observations, environmental notes, and outcomes are useful only when their evidence and limitations remain traceable. BloomClock combines structured SQLite records with Hindsight narrative retrieval to support explainable batch comparisons without overstating predictive accuracy.

## How it works

1. Create a batch record with its arrival date, quantity, initial maturity, source, and environmental or handling parameters.
2. Record dated observations to build a batch lifecycle timeline.
3. Configure a target scenario with a variety, date, required stage, and quantity.
4. Evaluate candidate batches. FastAPI ranks current-stage compatibility; historical similarity contributes only when at least two distinct, Hindsight-recalled outcomes link to structured SQLite records.
5. Record the observed outcome. SQLite stores the structured result, and BloomClock asks Hindsight to retain a narrative for later retrieval.

Scores are compatibility points for sorting options. They are not probabilities, opening-time forecasts, or scientifically validated predictions. With no qualifying history, batches can still be ranked by stage fit and the interface reports insufficient historical evidence.

## Features

- Batch data repository with search, current stage, quantity, source, and handling details.
- Dated bloom observations and a per-batch observation and outcome history.
- Target scenario configuration with variety, target date, required stage, and quantity.
- Explainable recommendation factors, excluded-batch reasons, recalled evidence, and limitations.
- Outcome recording that reduces the selected batch's available quantity.
- Hindsight status, semantic recall, and reflection endpoints, with explicit unavailable/error states.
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
  API -->|retain / recall / reflect| H[Hindsight Cloud]
  H -->|recalled batch IDs| API
  API -->|records, scores, evidence, limitations| UI
```

See [docs/architecture.md](docs/architecture.md) for the record relationships, endpoints, and evidence flow.

## Hindsight integration

Hindsight stores and retrieves narrative batch experience; SQLite remains the source of structured dates, stages, IDs, observations, and quantities. Meaningful observations and recorded outcomes are sent to the configured existing Hindsight bank. The Experiential Memory page calls the real backend recall and reflect endpoints. Recommendation code uses actual recalled batch IDs to select matching SQLite outcome rows; unlinked outcomes do not contribute historical scores.

The application does not create a Hindsight bank. Configure an API key with access to an existing bank. Without a working Hindsight connection, local batch, target-scenario, observation, and outcome records remain usable. Memory actions report their status, and recommendations fall back to stage fit with insufficient-history messaging; BloomClock does not substitute fabricated memories.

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
3. Resolve IDs found in actual Hindsight recall text to SQLite outcomes. Compare a candidate with distinct, same-flower outcome batches using outcome stage (45% of the history component), starting stage (30%), cultivar (15%), and handling-text overlap (10%). Missing optional comparisons are omitted and remaining weights are normalized.
4. Use a 50/50 combination of stage fit and historical similarity only when the candidate has at least two distinct comparable outcomes. Otherwise, sort by stage fit and state the evidence limitation.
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

Edit `backend/.env` only if using Hindsight. Set the key in the backend environment; do not put it in a Vite variable or commit it. The root [`.env.example`](.env.example) lists all supported settings without credentials. Frontend-specific proxy settings are in [`frontend/.env.example`](frontend/.env.example).

### Environment variables

| Variable | Used by | Default / purpose |
| --- | --- | --- |
| `HINDSIGHT_API_KEY` | Backend | Empty; API key for the configured Hindsight organization |
| `HINDSIGHT_BASE_URL` | Backend | `https://api.hindsight.ai` |
| `HINDSIGHT_BANK_ID` | Backend | `bloomclock`; ID of an existing bank |
| `BLOOMCLOCK_DB_PATH` | Backend | `backend/bloomclock.db`; optional SQLite file path |
| `FRONTEND_ORIGINS` | Backend | `http://localhost:5173,http://127.0.0.1:5173`; comma-separated CORS origins |
| `FRONTEND_ORIGIN` | Backend | Optional additional CORS origin |
| `VITE_API_BASE_URL` | Frontend | `/api`; set an absolute API URL to bypass the Vite proxy |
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

Set `FRONTEND_ORIGINS` to the exact Vercel production origin(s), comma-separated and without trailing slashes. Set `HINDSIGHT_API_KEY` to a newly rotated backend-only key and `HINDSIGHT_BANK_ID` to the existing bank you intend to use. Do not reuse the previously exposed key. `HINDSIGHT_BASE_URL` defaults to `https://api.hindsight.ai`. Never define the Hindsight key as a Vercel or `VITE_` variable.

The persistent disk keeps SQLite records through service restarts and redeploys. This single-instance SQLite setup is not suitable for horizontal scaling or concurrent multi-instance deployment; arrange backups for the mounted database. SQLite commits operational records independently of Hindsight retention, so a failed memory write leaves the SQLite record intact but is not automatically retried.

### Vercel frontend

Create a Vercel project from this repository with **Root Directory** `frontend`, **Framework Preset** `Vite`, **Build Command** `npm run build`, and **Output Directory** `dist`. Set this build-time environment variable:

| Variable | Value |
| --- | --- |
| `VITE_API_BASE_URL` | `https://<your-render-service>.onrender.com/api` |

Replace the example host with the Render service's actual public URL. Add the exact Vercel production origin (and any custom production domain) to the Render `FRONTEND_ORIGINS` value. Vite's `/api` proxy is for local development only; production requests use `VITE_API_BASE_URL`.

Before making the services public, configure the rotated Hindsight key and existing bank, verify `/health`, and address the application's current lack of authentication and per-studio authorization. CORS is not access control; the current API must not be treated as private or multi-tenant.

## Demo workflow

Create a batch record → add an observation → configure a target scenario → compare candidate batches → record the observed outcome → return later and rerun the comparison. With a reachable Hindsight bank, retained narratives can be recalled and reflected on in Experiential Memory. Without it, the interface shows the unavailable state and keeps the local structured workflow available.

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

- No account system, authentication, authorization, or multi-user separation is implemented.
- Hindsight requires network access, a valid key, and access to the configured existing bank.
- The ranking is deterministic and evidence-limited; it does not predict opening time or guarantee event readiness.
- The standalone conditioning-day endpoint uses fixed unvalidated heuristics and is not part of the main recommendation ranking.
- The interface has no screenshot assets checked into the repository yet.
- Live Hindsight integration tests require a reachable test bank and write uniquely marked QA memories.

## Screenshots

No application screenshots are currently included. Add reviewed screenshots here when they are available; do not use synthetic demo data in a way that could be mistaken for observed records.

## Future improvements

- Add verified horticultural datasets and a documented evaluation before considering predictive claims.
- Add authentication and per-studio data isolation.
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
