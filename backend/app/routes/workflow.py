from fastapi import APIRouter, HTTPException

from app.algorithms.batch_matcher import match_and_rank_batches
from app.database import connect
from app.models.workflow import BatchCreate, BatchUpdate, EventCreate, ObservationCreate, OutcomeCreate
from app.services.hindsight_service import HindsightOperationError, hindsight_service

router = APIRouter(tags=["BloomClock workflow"])


def row_dict(row):
    return dict(row) if row else None


def batch_response(row):
    """Expose domain names while retaining legacy keys used by the UI."""
    result = row_dict(row)
    if result:
        result.update({
            "batch_id": result["id"],
            "flower_name": result["flower"],
            "arrival_date": result["received_date"],
            "initial_bloom_stage": result["initial_bloom_stage"],
            "handling_notes": result["notes"],
            "is_synthetic": bool(result["is_synthetic"]),
            "is_historical": bool(result["is_historical"]),
        })
    return result


def event_response(row):
    result = row_dict(row)
    if result:
        result.update({
            "event_id": result["id"],
            "event_name": result["name"],
            "desired_bloom_stage": result["desired_stage"],
            "required_quantity": result["stem_count"],
        })
    return result


def label_synthetic_memories(memories: list[dict]) -> list[dict]:
    """Mark recalled demo records using their narrative or local batch record."""
    batch_ids = {str(batch_id) for item in memories for batch_id in item["batch_ids"]}
    synthetic_ids = set()
    if batch_ids:
        with connect() as db:
            rows = db.execute(
                f"SELECT id FROM batches WHERE is_synthetic=1 AND CAST(id AS TEXT) IN ({','.join('?' for _ in batch_ids)})",
                tuple(batch_ids),
            ).fetchall()
        synthetic_ids = {str(row["id"]) for row in rows}
    for item in memories:
        item["is_synthetic"] = (
            item["text"].startswith("ILLUSTRATIVE SYNTHETIC EXPERIENCE")
            or any(batch_id in synthetic_ids for batch_id in item["batch_ids"])
        )
    return memories


@router.get("/batches")
def list_batches():
    with connect() as db:
        rows = db.execute("""SELECT b.*,
            (SELECT o.bloom_stage FROM observations o WHERE o.batch_id=b.id ORDER BY o.observed_on DESC, o.id DESC LIMIT 1) AS latest_observed_stage,
            (SELECT o.observed_on FROM observations o WHERE o.batch_id=b.id ORDER BY o.observed_on DESC, o.id DESC LIMIT 1) AS latest_observed_on
            FROM batches b WHERE b.is_historical=0 ORDER BY b.received_date DESC, b.id DESC""").fetchall()
    return [batch_response(r) for r in rows]


@router.post("/batches", status_code=201)
def create_batch(payload: BatchCreate):
    with connect() as db:
        cursor = db.execute(
            """INSERT INTO batches(flower,cultivar,supplier,received_date,quantity,current_stage,
               initial_bloom_stage,notes,is_synthetic) VALUES(?,?,?,?,?,?,?,?,?)""",
            (payload.flower, payload.cultivar, payload.supplier, payload.received_date.isoformat(),
             payload.quantity, payload.current_stage, payload.current_stage, payload.notes.strip(),
             int(payload.is_synthetic)),
        )
        return batch_response(db.execute("SELECT * FROM batches WHERE id=?", (cursor.lastrowid,)).fetchone())


@router.put("/batches/{batch_id}")
def update_batch(batch_id: int, payload: BatchUpdate):
    with connect() as db:
        cursor = db.execute(
            """UPDATE batches SET flower=?,cultivar=?,supplier=?,received_date=?,quantity=?,
               initial_bloom_stage=?,notes=? WHERE id=?""",
            (
                payload.flower,
                payload.cultivar,
                payload.supplier,
                payload.received_date.isoformat(),
                payload.quantity,
                payload.initial_bloom_stage,
                payload.notes.strip(),
                batch_id,
            ),
        )
        if cursor.rowcount == 0:
            raise HTTPException(404, "Batch not found")
        return batch_response(db.execute("SELECT * FROM batches WHERE id=?", (batch_id,)).fetchone())


@router.post("/batches/{batch_id}/observations", status_code=201)
async def add_observation(batch_id: int, payload: ObservationCreate):
    with connect() as db:
        batch = row_dict(db.execute("SELECT * FROM batches WHERE id=?", (batch_id,)).fetchone())
        if not batch:
            raise HTTPException(404, "Batch not found")
        previous = db.execute(
            "SELECT bloom_stage FROM observations WHERE batch_id=? ORDER BY observed_on DESC,id DESC LIMIT 1",
            (batch_id,),
        ).fetchone()
        previous_stage = previous["bloom_stage"] if previous else batch["current_stage"]
        cursor = db.execute("INSERT INTO observations(batch_id,observed_on,bloom_stage,notes) VALUES(?,?,?,?)", (batch_id, payload.observed_on.isoformat(), payload.bloom_stage.strip(), payload.notes.strip()))
        latest = db.execute("SELECT MAX(observed_on) AS observed_on FROM observations WHERE batch_id=?", (batch_id,)).fetchone()["observed_on"]
        if payload.observed_on.isoformat() >= latest:
            db.execute("UPDATE batches SET current_stage=? WHERE id=?", (payload.bloom_stage.strip(), batch_id))
        observations = [dict(row) for row in db.execute(
            "SELECT observed_on,bloom_stage,notes FROM observations WHERE batch_id=? ORDER BY observed_on,id",
            (batch_id,),
        ).fetchall()]
        observation = row_dict(db.execute("SELECT * FROM observations WHERE id=?", (cursor.lastrowid,)).fetchone())

    meaningful = payload.bloom_stage.strip().casefold() != previous_stage.strip().casefold() or bool(payload.notes.strip())
    observation["memory_saved"] = False
    observation["memory_status"] = "skipped" if not meaningful else "not_saved"
    if meaningful:
        narrative = _batch_memory_narrative(batch, observations)
        try:
            await hindsight_service.retain(
                content=narrative,
                context="Meaningful daily flower-batch bloom observation",
                metadata={"batch_id": str(batch_id), "kind": "daily_observation"},
            )
            observation["memory_saved"] = True
            observation["memory_status"] = "connected"
        except HindsightOperationError as exc:
            observation["memory_status"] = exc.code
            observation["memory_error"] = hindsight_service.message_for(exc.code)
    return observation


def _batch_memory_narrative(batch: dict, observations: list[dict], final_outcome: dict | None = None) -> str:
    observation_text = "; ".join(
        f"{item['observed_on']}: {item['bloom_stage']} stage" + (f"; notes: {item['notes']}" if item["notes"] else "")
        for item in observations
    ) or "No dated observations recorded yet."
    details = [
        f"Batch ID: {batch['id']}",
        f"Flower variety: {batch['flower']}",
        f"Cultivar: {batch['cultivar'] or 'not specified'}",
        f"Source organization: {batch.get('supplier') or 'not specified'}",
        f"Initial bloom stage: {batch['initial_bloom_stage'] or batch['current_stage']}",
        f"Arrival date: {batch['received_date']}",
        f"Handling conditions: {batch['notes'] or 'not specified'}",
        f"Dated observations: {observation_text}",
    ]
    if final_outcome:
        details.append(
            f"Final outcome: {final_outcome['actual_stage']} on {final_outcome['recorded_on']}; "
            f"target date {final_outcome['event_date']}; {final_outcome['notes'] or 'no additional outcome notes'}"
        )
    else:
        details.append("Final outcome: not yet known.")
    return ". ".join(details)


@router.get("/batches/{batch_id}/observations")
def list_observations(batch_id: int):
    with connect() as db:
        if not db.execute("SELECT id FROM batches WHERE id=?", (batch_id,)).fetchone():
            raise HTTPException(404, "Batch not found")
        rows = db.execute("SELECT * FROM observations WHERE batch_id=? ORDER BY observed_on,id", (batch_id,)).fetchall()
    return [dict(r) for r in rows]


@router.get("/batches/{batch_id}/outcomes")
def list_batch_outcomes(batch_id: int):
    """Return recorded event outcomes associated with one batch."""
    with connect() as db:
        if not db.execute("SELECT id FROM batches WHERE id=?", (batch_id,)).fetchone():
            raise HTTPException(404, "Batch not found")
        rows = db.execute(
            "SELECT o.*,e.name AS event_name,e.event_date,e.flower_name,e.desired_stage "
            "FROM outcomes o JOIN events e ON e.id=o.event_id "
            "WHERE o.batch_id=? ORDER BY o.recorded_on DESC,o.id DESC",
            (batch_id,),
        ).fetchall()
    return [dict(row) for row in rows]


@router.get("/events")
def list_events():
    with connect() as db:
        rows = db.execute("SELECT * FROM events ORDER BY event_date,id").fetchall()
    return [event_response(r) for r in rows]


@router.post("/events", status_code=201)
async def create_event(payload: EventCreate):
    with connect() as db:
        cursor = db.execute(
            "INSERT INTO events(name,flower_name,event_date,desired_stage,stem_count) VALUES(?,?,?,?,?)",
            (payload.name, payload.flower_name, payload.event_date.isoformat(), payload.desired_stage, payload.stem_count),
        )
        event = event_response(db.execute("SELECT * FROM events WHERE id=?", (cursor.lastrowid,)).fetchone())
        inventory = db.execute(
            "SELECT id,flower,cultivar,initial_bloom_stage,notes FROM batches WHERE (?='' OR lower(flower)=lower(?)) ORDER BY id DESC LIMIT 20",
            (payload.flower_name, payload.flower_name),
        ).fetchall()
    batch_context = "; ".join(
        f"Batch ID: {row['id']}, {row['flower']} {row['cultivar']}, starting stage {row['initial_bloom_stage']}, handling: {row['notes']}"
        for row in inventory
    )
    query = (
        f"Historical bloom batch experiences for {payload.flower_name or 'any variety'}; "
        f"target date {payload.event_date.isoformat()}; required bloom stage {payload.desired_stage}; "
        f"required quantity {payload.stem_count}. Comparable current inventory: {batch_context or 'not available'}"
    )
    try:
        memories = await hindsight_service.recall(query)
        memory_status = "connected"
        memory_error = None
    except HindsightOperationError as exc:
        memories, memory_status, memory_error = [], exc.code, exc.code
    event["historical_memories"] = memories
    event["memory_status"] = memory_status
    if memory_error:
        event["memory_error"] = memory_error
    return event


@router.get("/events/{event_id}/recommendations")
async def recommendations(event_id: int):
    with connect() as db:
        event = row_dict(db.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone())
        if not event:
            raise HTTPException(404, "Event not found")
        batches = [dict(r) for r in db.execute("""SELECT b.*, COALESCE((SELECT o.bloom_stage FROM observations o WHERE o.batch_id=b.id ORDER BY o.observed_on DESC,o.id DESC LIMIT 1),b.current_stage) AS current_bloom_stage, b.quantity AS available_quantity, b.flower AS flower_name FROM batches b""").fetchall()]
        history_rows = db.execute("""SELECT b.id AS batch_id,b.flower AS flower_name,b.cultivar,b.initial_bloom_stage,b.notes AS handling_conditions,b.is_synthetic,o.actual_stage AS actual_outcome,o.recorded_on,e.event_date,e.desired_stage FROM outcomes o JOIN batches b ON b.id=o.batch_id JOIN events e ON e.id=o.event_id ORDER BY o.recorded_on DESC LIMIT 100""").fetchall()
    comparable_context = "; ".join(
        f"Batch ID: {b['id']}; {b['flower']} {b['cultivar']}; current stage {b['current_bloom_stage']}; "
        f"initial stage {b['initial_bloom_stage']}; handling {b['notes']}"
        for b in batches if not event["flower_name"] or b["flower"].casefold() == event["flower_name"].casefold()
    )
    try:
        memories = await hindsight_service.recall(
            f"Historical batch experiences for {event['flower_name'] or 'cut flowers'}; "
            f"target date {event['event_date']}; required stage {event['desired_stage']}; "
            f"quantity {event['stem_count']}; current comparable batches: {comparable_context or 'none'}"
        )
        memory_status = "connected"
        memory_error = None
    except HindsightOperationError as exc:
        memories, memory_status, memory_error = [], exc.code, exc.code
    label_synthetic_memories(memories)
    retrieved_ids = {str(batch_id) for item in memories for batch_id in item["batch_ids"]}
    matched_history = [dict(row) for row in history_rows if str(row["batch_id"]) in retrieved_ids]
    ranking = match_and_rank_batches(
        event_date=event["event_date"],
        desired_flower=event["flower_name"],
        desired_bloom_stage=event["desired_stage"],
        required_quantity=event["stem_count"],
        available_batches=batches,
        historical_batches=matched_history,
    )
    for recommendation in ranking["recommendations"]:
        recommendation["score"] = recommendation["compatibility_score"]
        recommendation["suitable"] = True
        recommendation["reason"] = "; ".join(
            factor.get("explanation", f"{factor['name']}: {factor['score_points']} points")
            for factor in recommendation["matching_factors"]
        )
    evidence = [{"source": "Hindsight", **memory_item} for memory_item in memories]
    evidence += [{"source": "SQLite record linked by Hindsight batch ID", "batch_ids": [row["batch_id"]], "is_synthetic": bool(row["is_synthetic"]), "text": (
        f"Batch ID: {row['batch_id']}; {row['flower_name']} {row['cultivar'] or ''}; "
        f"initial stage {row['initial_bloom_stage']}; observed outcome {row['actual_outcome']} "
        f"for {row['event_date']} target scenario seeking {row['desired_stage']}"
    )} for row in matched_history]
    result = {"event": event, **ranking, "historical_evidence": evidence, "memory_status": memory_status, "limitations": ["Compatibility scores rank observed similarities; they are not biological predictions or probabilities.", "No biological opening durations are assumed.", "Human review is required before allocation."]}
    if memory_error:
        result["memory_error"] = hindsight_service.message_for(memory_error)
    return result


@router.post("/events/{event_id}/outcomes", status_code=201)
async def record_outcome(event_id: int, payload: OutcomeCreate):
    with connect() as db:
        event = row_dict(db.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone())
        if not event:
            raise HTTPException(404, "Event not found")
        batch = row_dict(db.execute("SELECT * FROM batches WHERE id=?", (payload.batch_id,)).fetchone()) if payload.batch_id else None
        if payload.batch_id and not batch:
            raise HTTPException(404, "Batch not found")
        if batch and payload.stems_used > batch["quantity"]:
            raise HTTPException(400, "Stems used cannot exceed the batch quantity")
        cursor = db.execute("INSERT INTO outcomes(event_id,batch_id,recorded_on,actual_stage,stems_used,notes) VALUES(?,?,?,?,?,?)", (event_id, payload.batch_id, payload.recorded_on.isoformat(), payload.actual_stage.strip(), payload.stems_used, payload.notes.strip()))
        if batch:
            db.execute("UPDATE batches SET quantity=MAX(0,quantity-?) WHERE id=?", (payload.stems_used, batch["id"]))
        outcome_id = cursor.lastrowid
        observations = [dict(row) for row in db.execute(
            "SELECT observed_on,bloom_stage,notes FROM observations WHERE batch_id=? ORDER BY observed_on,id",
            (batch["id"],),
        ).fetchall()] if batch else []
    if not batch:
        # Keep an explicit, identifiable outcome memory even when no inventory
        # batch was linked to the event.
        narrative = (
            f"Batch ID: unspecified. Target variety: {event['flower_name'] or 'not specified'}. "
            f"Target date: {event['event_date']}. Required bloom stage: {event['desired_stage']}. "
            f"Final outcome: {payload.actual_stage} on {payload.recorded_on.isoformat()}. "
            f"Outcome notes: {payload.notes or 'none'}"
        )
    else:
        final = {
            "actual_stage": payload.actual_stage,
            "recorded_on": payload.recorded_on.isoformat(),
            "event_date": event["event_date"],
            "notes": payload.notes,
        }
        narrative = _batch_memory_narrative(batch, observations, final)
    try:
        await hindsight_service.retain(
            content=narrative,
            context="Final flower-batch outcome for an event; a historical experience, not a guarantee.",
            metadata={"batch_id": str(batch["id"]) if batch else "unspecified", "outcome_id": str(outcome_id), "kind": "final_outcome"},
        )
        return {"outcome_id": outcome_id, "stored_in_sqlite": True, "stored_in_hindsight": True, "memory_status": "connected"}
    except HindsightOperationError as exc:
        return {
            "outcome_id": outcome_id,
            "stored_in_sqlite": True,
            "stored_in_hindsight": False,
            "memory_status": exc.code,
            "memory_error": hindsight_service.message_for(exc.code),
        }
