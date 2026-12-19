"""Idempotently seed the clearly labeled illustrative peony dataset.

Run from backend/: python seed_synthetic_data.py
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR.parent / ".env", override=False)

from app.database import connect, initialize_database  # noqa: E402
from app.services.hindsight_service import HindsightOperationError, HindsightService  # noqa: E402

DATA_PATH = BASE_DIR / "data" / "synthetic_seed.json"


def load_dataset() -> dict:
    dataset = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    if "ILLUSTRATIVE SYNTHETIC DATA" not in dataset.get("dataset_label", ""):
        raise ValueError("Dataset must be labeled as illustrative synthetic data.")
    if len(dataset.get("batches", [])) != 20:
        raise ValueError("Expected exactly 20 illustrative batch records.")
    for batch in dataset["batches"]:
        if batch.get("is_synthetic") is not True:
            raise ValueError(f"Batch {batch.get('seed_key')} is not marked synthetic.")
        if not all(observation.get("is_synthetic") is True for observation in batch.get("observations", [])):
            raise ValueError(f"Observation for {batch.get('seed_key')} is not marked synthetic.")
        if batch.get("outcome") and batch["outcome"].get("is_synthetic") is not True:
            raise ValueError(f"Outcome for {batch.get('seed_key')} is not marked synthetic.")
    for event in dataset.get("events", []):
        if event.get("is_synthetic") is not True:
            raise ValueError(f"Event {event.get('seed_key')} is not marked synthetic.")
    return dataset


def seed_sqlite(dataset: dict) -> tuple[dict[str, int], int, int, int, int]:
    """Insert rows by stable seed keys. Existing seeded records are left alone."""
    batch_ids: dict[str, int] = {}
    inserted_batches = inserted_observations = inserted_outcomes = inserted_events = 0
    initialize_database()
    with connect() as db:
        for event in dataset["events"]:
            cursor = db.execute(
                """INSERT INTO events(seed_key,is_synthetic,name,flower_name,event_date,desired_stage,stem_count)
                   VALUES(?,?,?,?,?,?,?) ON CONFLICT(seed_key) DO NOTHING""",
                (event["seed_key"], 1, event["name"], event["flower_name"], event["event_date"], event["desired_stage"], event["stem_count"]),
            )
            inserted_events += cursor.rowcount

        event_ids = {}
        for event in dataset["events"]:
            reference = event["seed_key"].removeprefix("synthetic-")
            row = db.execute("SELECT id FROM events WHERE seed_key=?", (event["seed_key"],)).fetchone()
            event_ids[reference] = row["id"]

        for batch in dataset["batches"]:
            cursor = db.execute(
                """INSERT INTO batches(seed_key,is_synthetic,is_historical,flower,cultivar,supplier,received_date,
                   quantity,current_stage,initial_bloom_stage,notes) VALUES(?,?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(seed_key) DO NOTHING""",
                (batch["seed_key"], 1, 1, batch["flower"], batch["cultivar"], batch["supplier"], batch["received_date"],
                 batch["quantity"], batch["initial_bloom_stage"], batch["initial_bloom_stage"], batch["notes"]),
            )
            inserted_batches += cursor.rowcount
            row = db.execute("SELECT id FROM batches WHERE seed_key=?", (batch["seed_key"],)).fetchone()
            batch_ids[batch["seed_key"]] = row["id"]

            for observation in batch.get("observations", []):
                observation_key = f"{batch['seed_key']}:observation:{observation['date']}"
                cursor = db.execute(
                    """INSERT INTO observations(seed_key,is_synthetic,batch_id,observed_on,bloom_stage,notes)
                       VALUES(?,?,?,?,?,?) ON CONFLICT(seed_key) DO NOTHING""",
                    (observation_key, 1, row["id"], observation["date"], observation["stage"], observation["notes"]),
                )
                inserted_observations += cursor.rowcount

            outcome = batch.get("outcome")
            if outcome:
                event_id = event_ids[outcome["event_key"]]
                outcome_key = f"{batch['seed_key']}:outcome"
                cursor = db.execute(
                    """INSERT INTO outcomes(seed_key,is_synthetic,event_id,batch_id,recorded_on,actual_stage,stems_used,notes)
                       VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(seed_key) DO NOTHING""",
                    (outcome_key, 1, event_id, row["id"], outcome["recorded_on"], outcome["actual_stage"], outcome["stems_used"], outcome["notes"]),
                )
                inserted_outcomes += cursor.rowcount
    return batch_ids, inserted_batches, inserted_observations, inserted_outcomes, inserted_events


def memory_text(batch: dict, batch_id: int) -> str:
    observations = "; ".join(
        f"{item['date']}: {item['stage']} (notes: {item['notes']})"
        for item in batch.get("observations", [])
    ) or "No dated observations recorded."
    outcome = batch.get("outcome")
    outcome_text = "Final outcome: not recorded."
    if outcome:
        outcome_text = (
            f"Final outcome: {outcome['actual_stage']} recorded {outcome['recorded_on']} "
            f"for target scenario {outcome['event_key']}; {outcome['notes']}"
        )
    return (
        f"ILLUSTRATIVE SYNTHETIC EXPERIENCE; fictional software demonstration data, not observational research. "
        f"Synthetic seed key: {batch['seed_key']}. Batch ID: {batch_id}. "
        f"Flower variety: {batch['flower']}; cultivar: {batch['cultivar']}; supplier: {batch['supplier']}. "
        f"Initial bloom stage: {batch['initial_bloom_stage']}; arrival date: {batch['received_date']}. "
        f"Handling conditions: {batch['notes']}. Dated observations: {observations}. {outcome_text} "
        "These fictional observations demonstrate memory retrieval only and do not establish scientific prediction accuracy."
    )


async def seed_hindsight(dataset: dict, batch_ids: dict[str, int]) -> tuple[int, str | None]:
    service = HindsightService()
    retained = 0
    try:
        status = await service.status()
        if status["status"] != "connected":
            return retained, f"{status['status']}: {status['message']}"

        for batch in dataset["batches"]:
            memory_key = f"synthetic-memory:{batch['seed_key']}"
            with connect() as db:
                exists = db.execute("SELECT 1 FROM seed_memory_records WHERE seed_key=?", (memory_key,)).fetchone()
            if exists:
                continue

            batch_id = batch_ids[batch["seed_key"]]
            await service.retain(
                content=memory_text(batch, batch_id),
                context="Illustrative synthetic batch lifecycle experience for BloomClock demonstration.",
                metadata={"batch_id": str(batch_id), "seed_key": batch["seed_key"], "kind": "synthetic_seed"},
            )
            # Mark only after the real SDK retain returns successfully. A failed
            # write remains retryable on the next script run.
            with connect() as db:
                db.execute("INSERT INTO seed_memory_records(seed_key) VALUES(?) ON CONFLICT(seed_key) DO NOTHING", (memory_key,))
            retained += 1
        return retained, None
    except HindsightOperationError as exc:
        return retained, f"{exc.code}: {service.message_for(exc.code)}"
    finally:
        await service.close()


def main() -> int:
    try:
        dataset = load_dataset()
        batch_ids, batches, observations, outcomes, events = seed_sqlite(dataset)
    except Exception as exc:
        print(f"Synthetic SQLite seeding failed: {type(exc).__name__}: {exc}")
        return 1

    print(dataset["dataset_label"])
    print(f"SQLite seed complete: {batches} batches, {observations} observations, {outcomes} outcomes, {events} target scenarios inserted; existing seed records were retained.")
    try:
        retained, memory_error = asyncio.run(seed_hindsight(dataset, batch_ids))
    except Exception as exc:
        print(f"Memory seeding could not be completed: {type(exc).__name__}. Synthetic records are in SQLite; no Hindsight success was recorded.")
        return 1
    if memory_error:
        print(f"Memory seeding could not be completed: {memory_error}. Synthetic records are in SQLite; failed Hindsight writes remain retryable.")
        return 1
    print(f"Hindsight seeding complete: {retained} new synthetic experience memories retained; previously retained seed memories were skipped.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
