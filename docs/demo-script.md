# BloomClock demo script

## Preparation

Start the API and Vite using the root README, then register a demo account. Hindsight operations are disabled for account data until tenant isolation is verified.

Use only a disposable local database for optional synthetic seed data. Do not configure shared Hindsight credentials for public accounts or present synthetic records as observed research data.

## Walkthrough (about 5 minutes)

1. **Batch data:** Open Batch Data Repository and create a batch record. Review its variety, cultivar classification, arrival date, initial maturity, quantity, and environmental/handling notes.
2. **Observation:** Open that batch and record a dated stage and note. Show the observation in the batch history. Mention whether Hindsight retention was confirmed by the API response; do not imply it succeeded if status is unavailable.
3. **Target scenario:** Configure a target variety, date, required stage, and quantity in Target Scenario Analysis.
4. **Batch comparison:** Select the scenario in Predictive Bloom Intelligence. Explain current-stage fit, eligibility filtering, and returned evidence. Scores are compatibility points. If fewer than two distinct recalled outcome batches support a candidate, history does not change its score and the interface reports insufficient evidence.
5. **Outcome:** Record the observed stage and quantity used. Show the SQLite outcome and the batch's updated remaining quantity. Hindsight retention status is shown separately.
6. **Experiential Memory:** If Hindsight is reachable, retrieve experiences by variety and optionally reflect on the returned narratives. Otherwise, show the service status/error and explain that structured SQLite records remain available.
7. **Repeat:** Request recommendations again. Explain that historical scoring requires at least two distinct comparable recalled outcomes linked by batch ID; a single demo outcome is not enough.

## Closing note

BloomClock organizes records and provides an explainable ranking. Neither its compatibility score nor the standalone conditioning-day heuristic is a scientifically validated opening prediction or a guarantee.
