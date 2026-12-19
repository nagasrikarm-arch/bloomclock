# Architecture

BloomClock is a single-workspace React/Vite client backed by a FastAPI service. SQLite stores the structured operational records. Hindsight Cloud is an optional narrative-memory service; it is not the source of truth for IDs, dates, stages, or quantities.

## Components and data flow

```mermaid
flowchart LR
  Operator[Research or operations user] --> React[Experiential intelligence workspace]
  React -->|JSON over /api| FastAPI[FastAPI routes]
  FastAPI --> SQLite[(SQLite)]
  FastAPI --> Matcher[batch_matcher.py]
  Matcher --> FastAPI
  FastAPI -->|retain, recall, reflect| Hindsight[Hindsight Cloud]
  Hindsight -->|real recalled narratives and IDs| FastAPI
  FastAPI -->|records, compatibility score, evidence limits| React
```

1. The React client calls the central API helper in `frontend/src/services/api.js`. During development Vite proxies `/api` to `VITE_BACKEND_ORIGIN`.
2. FastAPI validates request payloads with Pydantic models and reads/writes SQLite through `backend/app/database.py`.
3. Observation and outcome narratives are retained when meaningful/recorded. Hindsight failures are reported as memory failures; they do not undo local workflow records.
4. For candidate comparisons, the API recalls actual Hindsight results, extracts batch IDs from returned text, and selects SQLite outcome rows linked to those IDs.
5. The matcher filters batch records and ranks current-stage fit. It uses a historical component only when a candidate has at least two distinct comparable outcomes. Missing history does not produce fabricated evidence.

## SQLite entities

```mermaid
erDiagram
  BATCHES ||--o{ OBSERVATIONS : has
  BATCHES o|--o{ OUTCOMES : used_for
  EVENTS ||--o{ OUTCOMES : records
  BATCHES {
    int id PK
    string flower
    string cultivar
    date received_date
    int quantity
    string current_stage
    boolean is_synthetic
    boolean is_historical
  }
  OBSERVATIONS {
    int id PK
    int batch_id FK
    date observed_on
    string bloom_stage
    string notes
  }
  EVENTS {
    int id PK
    string name
    string flower_name
    date event_date
    string desired_stage
    int stem_count
    boolean is_synthetic
  }
  OUTCOMES {
    int id PK
    int event_id FK
    int batch_id FK
    date recorded_on
    string actual_stage
    int stems_used
  }
```

The database schema is initialized on API startup and adds several columns for databases created by earlier versions. Dates are ISO calendar dates. Outcome recording checks that `stems_used` does not exceed the linked batch quantity, writes the outcome, and decrements that quantity. `seed_memory_records` tracks which synthetic narratives have been retained by the seed script.

## HTTP API

The application mounts the workflow and memory routers both at `/api` and at unprefixed paths. The React client uses `/api`.

| Method and path | Purpose |
| --- | --- |
| `GET /health` | Liveness check |
| `GET /api/batches` | Current non-historical inventory and latest observations |
| `POST /api/batches` | Create a batch |
| `GET /api/batches/{id}/observations` | List batch observations |
| `POST /api/batches/{id}/observations` | Record an observation; optionally retain a meaningful narrative |
| `GET /api/batches/{id}/outcomes` | List outcomes linked to a batch |
| `GET /api/events` | List target scenarios (legacy route name retained) |
| `POST /api/events` | Configure a target scenario and attempt an initial memory recall |
| `GET /api/events/{id}/recommendations` | Recall evidence and rank eligible batches |
| `POST /api/events/{id}/outcomes` | Record a scenario outcome and attempt Hindsight retention |
| `GET /api/memory/status` | Probe configured Hindsight access |
| `GET /api/memory/activity` | List recent local observation/outcome activity |
| `GET /api/memory/recall` | Semantic recall by batch variety and optional context |
| `POST /api/memory/reflect` | Ask Hindsight to summarize context and evidence limits |
| `POST /api/plans` | Return a standalone unvalidated conditioning-day heuristic |

## Hindsight behavior

`backend/app/services/hindsight_service.py` creates a reusable SDK client from `HINDSIGHT_BASE_URL`, `HINDSIGHT_API_KEY`, and `HINDSIGHT_BANK_ID`. Startup does not create a bank. `GET /memory/status` performs a low-budget recall probe. Recall returns actual Hindsight text and batch IDs parsed from that text. Reflect returns Hindsight's text and its `based_on` references when supplied by the SDK.

When the service is unavailable, status and memory endpoints return a user-facing error/status. Observation/outcome API responses distinguish local persistence from confirmed Hindsight retention. Recommendations continue with stage fit and state insufficient evidence. Local SQLite history is not silently substituted for retrieved Hindsight evidence.

Synthetic memory text and linked SQLite rows carry a synthetic flag so the UI can label them as demo evidence.

## Matching algorithm

`backend/app/algorithms/batch_matcher.py`:

- Requires a variety, desired stage, target date, and positive quantity.
- Excludes historical-only batches, mismatched varieties, invalid/incomplete batches, unavailable quantities, and quantities below target demand.
- Maps recognized stage labels to ordinal values and calculates stage closeness. The target date is not used to infer days to bloom.
- Links only SQLite outcomes whose batch IDs were present in an actual Hindsight recall result.
- Compares each candidate with same-flower outcomes using outcome stage, historical starting stage, cultivar, and handling text. The within-history weights are 45%, 30%, 15%, and 10%, with missing comparisons omitted and weights normalized.
- Requires two distinct comparable outcome batch IDs per candidate before the history component affects the result. The combined score weights stage and history equally (50% each).
- Returns score factors, linked IDs, evidence limitations, excluded batches, and a required human approval flag.

The result is an explainable compatibility index, not a probability, biological forecast, or accuracy claim. The standalone `/api/plans` route uses fixed day heuristics and is explicitly labelled unvalidated.

## Configuration and local operation

See the root [README](../README.md) for setup and run commands. CORS defaults to Vite's localhost origins and can be configured with `FRONTEND_ORIGINS` and `FRONTEND_ORIGIN`. `BLOOMCLOCK_DB_PATH` changes the SQLite file path. Hindsight credentials belong only in the backend environment.

## Explicit limitations

- No authentication, user accounts, or tenant separation.
- No scientifically validated opening-time model.
- A working Hindsight key and bank access are needed for live retain/recall/reflect operations.
- Synthetic example data is fictional and must remain visibly labelled.
