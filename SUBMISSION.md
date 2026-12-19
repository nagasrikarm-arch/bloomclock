# BloomClock — project submission

BloomClock — Experiential Intelligence for Predictive Bloom Dynamics — is an analytical platform built with React, FastAPI, SQLite, and optional Hindsight Cloud narrative memory.

## What is implemented

- SQLite-backed batch, observation, event, and outcome endpoints.
- React pages for batch data, target scenario analysis, predictive bloom intelligence, and Experiential Memory.
- Transparent inventory filtering and compatibility ranking scoped to the signed-in user's data.
- Registration, login, expiring HttpOnly sessions, CSRF checks, and server-enforced record ownership.
- Hindsight service code remains available, while public user-facing memory operations are disabled until tenant isolation is verified.
- Clearly labelled synthetic sample dataset, seeding utility, and visible synthetic labels.
- Python unit/API tests and frontend production build.

## Run and verify

Use the PowerShell installation and run steps in [README.md](README.md). The backend test suite and production build commands are listed there as well.

## Limitations

The compatibility ranking is not a probability or time-to-stage forecast. The separate `/api/plans` endpoint uses a fixed, unvalidated conditioning-day heuristic. The examples are fictional, and no scientific accuracy claim is made. Email verification/recovery are not available; SQLite is single-instance; public Hindsight operations remain disabled pending verified isolation.

## Team and roles

The repository history records Nagasrikarm as the initial commit author. No further contributor names or role assignments are documented in the repository; additional roles should be added only after verification.
