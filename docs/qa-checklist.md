# BloomClock manual QA checklist

Use a disposable SQLite database and a non-production Hindsight bank for write tests.

## Workflow and data integrity

- [ ] Start with empty SQLite; confirm batch records, target scenarios, outcomes, and Experiential Memory show empty states.
- [ ] Create a batch; verify its flower, cultivar, arrival date, stage, and quantity match the saved API record.
- [ ] Submit invalid or missing fields and zero/negative quantities; confirm the browser blocks invalid forms or FastAPI returns a readable validation message.
- [ ] Record a dated observation with notes; reopen the batch and verify the observation, current stage, and date. Add a backdated observation and verify it does not replace the newest stage.
- [ ] Configure a target scenario with a variety, date, required stage, and quantity; verify the saved scenario appears with those parameters.
- [ ] Request a batch comparison; verify variety, stage, and available quantity come from structured records and every score is described as compatibility points, not probability.
- [ ] Record an outcome for a batch; verify the outcome is shown and the remaining quantity is reduced by the structured `stems_used` value.
- [ ] Request recommendations again after the outcome; verify refreshed inventory and evidence are used.
- [ ] Record an outcome without a linked batch; verify it remains a local scenario outcome and its memory narrative says the batch is unspecified.

## Hindsight and errors

- [ ] With no API key configured, verify status says unavailable, recall and reflect show backend errors, and local batch/outcome records remain usable.
- [ ] With a valid test bank, retain an observation and outcome, recall by flower, and reflect on returned memories. Confirm only returned Hindsight text is displayed as recalled evidence.
- [ ] Verify batch IDs in recalled narratives link only to matching SQLite outcome rows; unrelated or unknown IDs must not contribute historical scores.
- [ ] Verify one distinct precedent does not change a score; at least two distinct comparable recalled outcomes are required for historical scoring.
- [ ] Break the backend URL temporarily; confirm the React UI gives a connection message, loading indicators stop, and retry works after the backend returns.
- [ ] Force an outcome-list endpoint error; confirm the Memory Centre shows an error instead of the empty-outcomes message.

## Synthetic records, accuracy claims, and layout

- [ ] Seed the clearly labelled synthetic dataset in a test database; confirm synthetic batches/scenarios/memories display a SYNTHETIC tag and outcomes are not presented as observed research data.
- [ ] Confirm no screen describes compatibility points or the conditioning-day heuristic as scientifically validated accuracy, probability, or a guarantee.
- [ ] At desktop width, inspect navigation, forms, recommendation evidence, and Memory Centre columns.
- [ ] At tablet and phone widths (for example 768 px and 375 px), confirm the menu opens/closes, fields remain usable, cards stack, and dialogs scroll without horizontal overflow.
