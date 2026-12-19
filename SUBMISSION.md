# BloomClock — project submission

BloomClock — Experiential Intelligence for Predictive Bloom Dynamics — is an analytical platform built with React, FastAPI, SQLite, and optional Hindsight Cloud narrative memory.

## What is implemented

- SQLite-backed batch, observation, event, and outcome endpoints.
- React pages for batch data, target scenario analysis, predictive bloom intelligence, and Experiential Memory.
- Transparent inventory filtering and compatibility ranking. Historical scoring uses only distinct outcomes linked from actual Hindsight recall results and requires two supporting outcome batch IDs per candidate.
- Hindsight status, retain, recall, and reflect integrations. Cloud access is optional; failures are surfaced and local records remain in SQLite.
- Clearly labelled synthetic sample dataset, seeding utility, and visible synthetic labels.
- Python unit/API tests and frontend production build.

## Run and verify

Use the PowerShell installation and run steps in [README.md](README.md). The backend test suite and production build commands are listed there as well.

## Limitations

The compatibility ranking is not a probability or time-to-stage forecast. The separate `/api/plans` endpoint uses a fixed, unvalidated conditioning-day heuristic. The examples are fictional, and no scientific accuracy claim is made. The project does not implement authentication or multi-tenant data separation. Live Hindsight behavior requires a working key and access to an existing bank.

## Team and roles

The repository history records Nagasrikarm as the initial commit author. No further contributor names or role assignments are documented in the repository; additional roles should be added only after verification.
