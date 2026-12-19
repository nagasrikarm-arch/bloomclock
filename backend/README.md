# BloomClock backend

The FastAPI backend owns request validation, SQLite workflow records, batch matching, and optional Hindsight calls. See the root [README](../README.md) for full project architecture, configuration, installation, and limitations.

## Configure Hindsight (optional)

BloomClock does not create Hindsight banks. Create or select an existing bank, then configure `HINDSIGHT_API_KEY`, `HINDSIGHT_BASE_URL`, and `HINDSIGHT_BANK_ID` in `backend/.env`. The key stays on the backend; do not expose it through Vite or commit it. With an empty key, local SQLite workflows remain usable and memory endpoints report the missing configuration.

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
