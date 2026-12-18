# BloomClock demo script

## Preparation

Start the API and Vite using the root README. For the local workflow, a fresh SQLite database is enough. To demonstrate live recall and reflection, configure a test Hindsight bank with a key that can access it. The app does not create the bank.

Optionally, in a disposable database with working Hindsight credentials, run `python seed_synthetic_data.py` from `backend/`. This inserts fictional records and attempts to retain synthetic-labelled memories. The UI should show DEMO tags. Do not present these records as real florist history.

## Walkthrough (about 5 minutes)

1. **Inventory:** Open Batch Inventory and add a batch. Point out its flower, cultivar, arrival date, starting stage, quantity, and handling notes.
2. **Observation:** Open that batch and record a dated stage and note. Show the observation in the batch history. Mention whether Hindsight retention was confirmed by the API response; do not imply it succeeded if status is unavailable.
3. **Event:** Create an event with a flower, date, desired stage, and required number of stems.
4. **Recommendation:** Select the event in Recommendations. Explain current-stage fit, required quantity filtering, and any returned evidence. Scores are compatibility points. If fewer than two distinct recalled outcome batches support a candidate, history does not change its score and the screen reports insufficient evidence.
5. **Outcome:** Record the actual stage and stems used. Show the SQLite outcome and the batch's updated remaining quantity. Hindsight retention status is shown separately.
6. **Memory Centre:** If Hindsight is reachable, recall the flower and optionally reflect on the returned memories. Otherwise, show the service status/error and explain that local records remain available.
7. **Repeat:** Request recommendations again. Explain that historical scoring requires at least two distinct comparable recalled outcomes linked by batch ID; a single demo outcome is not enough.

## Closing note

BloomClock organizes records and provides an explainable ranking. Neither its compatibility score nor the standalone conditioning-day heuristic is a scientifically validated opening prediction or a guarantee.
