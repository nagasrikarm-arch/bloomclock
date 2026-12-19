# BloomClock backend

The FastAPI backend owns request validation, authentication, SQLite workflow records, and batch matching. Public account routes disable Hindsight calls until per-user memory isolation is verified. See the root [README](../README.md) for project architecture and deployment configuration.

## Configure Hindsight (optional)

Do not configure Hindsight credentials in the public deployment. The low-level SDK adapter and opt-in seed tooling remain for isolated development only; account-facing Hindsight routes are disabled because this configuration does not prove tenant isolation.

## Run from `backend/` in PowerShell

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` for the interactive API reference.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

For real Cloud coverage, configure a test key and existing bank, then opt in. The test writes one uniquely marked QA narrative and runs retain, recall, and reflect against that bank.

```powershell
$env:HINDSIGHT_RUN_LIVE_TESTS = "1"
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_hindsight_service.py -v
```

The synthetic dataset is optional, fictional, and explicitly labelled. To seed a local database and attempt to retain the labelled narratives in Hindsight:

```powershell
.\.venv\Scripts\python.exe seed_synthetic_data.py
```

The seed script writes SQLite records first, then tries Hindsight. If the memory service is unavailable, the SQLite rows remain, the script reports the failed Hindsight step, and a later run can retry the labelled memory writes.

Do not use synthetic records as evidence of observed batch outcomes or scientific accuracy. See [data/README.md](data/README.md).
