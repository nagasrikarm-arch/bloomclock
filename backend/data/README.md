# BloomClock illustrative synthetic seed data

`synthetic_seed.json` contains 20 fictional historical peony batches across three illustrative cultivars: Sarah Bernhardt, Coral Charm, and Duchesse de Nemours. The data includes tight buds, showing-colour, half-open, and fully open starting stages; early, ready, late, and unexpected outcomes; and batches with intentionally sparse observation histories.

There are 52 dated observation records, 20 outcome records, four completed illustrative events, and three future event scenarios dated in January 2027. Suppliers are fictional. Every batch, observation, outcome, and event is explicitly marked `is_synthetic: true`. The batch notes and dataset label also say the records are illustrative.

This is fabricated demonstration data. It is not actual florist research, does not represent validated horticultural measurements, and must not be used to claim scientific prediction accuracy. Sparse-history cases are included to demonstrate why missing evidence should stay visible.

## Seed safely

From the `backend/` directory run:

```powershell
.\.venv\Scripts\python.exe seed_synthetic_data.py
```

Stable `seed_key` values and SQLite unique indexes prevent duplicate batches, observations, outcomes, or events on reruns. Seeded batches are marked historical and excluded from live inventory recommendations.

The script also checks the existing Hindsight bank and retains one narrative per synthetic batch through the real SDK. Successfully retained seed memories are recorded in SQLite so normal reruns skip them. If Hindsight is missing or unreachable, the script prints that memory seeding could not be completed and exits with a failure status; it never claims that memory writes succeeded.
