# Architecture

BloomClock is a React/Vite client backed by FastAPI. Registration and server-managed sessions identify each user, and SQLite stores user-owned structured operational records. Hindsight Cloud is not enabled for account data because the configured adapter uses a shared bank without verified tenant isolation.

## Components and data flow

```mermaid
flowchart LR
  Operator[Research or operations user] --> React[Experiential intelligence workspace]
  React -->|JSON over /api| FastAPI[FastAPI routes]
  FastAPI --> SQLite[(SQLite)]
  FastAPI --> Matcher[batch_matcher.py]
  Matcher --> FastAPI
  FastAPI -. disabled pending tenant isolation .-> Hindsight[Hindsight Cloud]
  FastAPI -->|records, compatibility score, evidence limits| React
```

1. The React client calls the central API helper in `frontend/src/services/api.js`. Vite proxies `/api` in development; Vercel rewrites `/api/*` through the same-origin frontend host to Render.
2. FastAPI validates request payloads with Pydantic models and reads/writes SQLite through `backend/app/database.py`.
3. Observations and outcomes belong to the authenticated user and remain in SQLite.
4. Candidate comparisons query only that user's batches and outcomes. Hindsight is disabled on public routes pending a verified isolation design.
5. The matcher filters the current user's batch records and ranks current-stage fit. Historical memory evidence is unavailable while Hindsight remains disabled.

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
| `POST /api/events/{id}/outcomes` | Record a user-owned scenario outcome |
| `GET /api/memory/status` | Report that Hindsight is disabled pending tenant isolation |
| `GET /api/memory/activity` | List recent local observation/outcome activity |
| `GET /api/memory/recall` | Semantic recall by batch variety and optional context |
| `POST /api/memory/reflect` | Returns 503 while Hindsight is disabled |
| `POST /api/plans` | Return a standalone unvalidated conditioning-day heuristic |

## Authentication and ownership

Passwords use scrypt. Random opaque session tokens are stored as SHA-256 hashes with finite expirations. The default “Keep me logged in” option sets a Secure, HttpOnly, SameSite=Lax cookie for 90 days; active sessions extend the same database row when 30 days or less remain. An unchecked option uses a browser-session cookie and a 24-hour server expiry, renewed while active. State-changing endpoints require a matching CSRF token and allowlisted Origin. User IDs are obtained from the server-side session, never request payloads. Additive migrations preserve existing users and sessions, and leave pre-authentication workflow rows unowned and inaccessible rather than assigning them to an arbitrary first account.

## Hindsight behavior

`backend/app/services/hindsight_service.py` contains the reusable SDK adapter, but the account-facing routes do not call it. Status reports `disabled_for_multi_user_isolation`; recall and reflect return 503. This avoids accidental disclosure through a shared bank. Re-enable only after verified Hindsight tenant isolation and dedicated isolation tests.

Observation/outcome API responses distinguish local persistence from disabled memory retention. Recommendations use only local records owned by the current user.

Synthetic memory text and linked SQLite rows carry a synthetic flag so the UI can label them as demo evidence.

## Matching algorithm

`backend/app/algorithms/batch_matcher.py`:

- Requires a variety, desired stage, target date, and positive quantity.
- Excludes historical-only batches, mismatched varieties, invalid/incomplete batches, unavailable quantities, and quantities below target demand.
- Maps recognized stage labels to ordinal values and calculates stage closeness. The target date is not used to infer days to bloom.
- Public account recommendations use current-stage fit only while shared Hindsight memory is disabled.
- Returns score factors, linked IDs, evidence limitations, excluded batches, and a required human approval flag.

The result is an explainable compatibility index, not a probability, biological forecast, or accuracy claim. The standalone `/api/plans` route uses fixed day heuristics and is explicitly labelled unvalidated.

## Configuration and local operation

See the root [README](../README.md) for setup and run commands. CORS and authentication Origin checks use `FRONTEND_ORIGINS`; `BLOOMCLOCK_DB_PATH` changes the SQLite path. Do not configure Hindsight credentials for public user data.

## Explicit limitations

- Email verification and account recovery are not configured.
- Hindsight per-user isolation remains unimplemented, so public memory operations are disabled.
- No scientifically validated opening-time model.
- Hindsight retain/recall/reflect require verified per-user isolation before being re-enabled.
- Synthetic example data is fictional and must remain visibly labelled.
