from fastapi import APIRouter, HTTPException, Query, Depends, Request

from app.models.memory import MemoryReflectRequest
from app.services.hindsight_service import HindsightOperationError, hindsight_service
from app.database import connect
from app.auth import current_user, owner_id

router = APIRouter(prefix="/memory", tags=["Hindsight memory"], dependencies=[Depends(current_user)])


@router.get("/activity")
def memory_activity(request: Request):
    """List recent local experience records without claiming Hindsight retention."""
    with connect() as db:
        rows = db.execute("""
            SELECT * FROM (
                SELECT 'observation' AS kind,o.observed_on AS activity_date,o.batch_id,
                    b.flower,b.cultivar,o.bloom_stage AS detail,o.notes,b.is_synthetic
                FROM observations o JOIN batches b ON b.id=o.batch_id WHERE o.owner_id=?
                UNION ALL
                SELECT 'outcome' AS kind,o.recorded_on AS activity_date,o.batch_id,
                    COALESCE(b.flower,e.flower_name,'Flowers') AS flower,
                    COALESCE(b.cultivar,'') AS cultivar,o.actual_stage AS detail,
                    o.notes,CASE WHEN b.is_synthetic=1 OR e.is_synthetic=1 THEN 1 ELSE 0 END AS is_synthetic
                FROM outcomes o JOIN events e ON e.id=o.event_id
                LEFT JOIN batches b ON b.id=o.batch_id WHERE o.owner_id=?
            ) ORDER BY activity_date DESC LIMIT 8
        """, (owner_id(request), owner_id(request))).fetchall()
    return [dict(row) for row in rows]


def _raise_memory_error(error: HindsightOperationError) -> None:
    raise HTTPException(
        status_code=503,
        detail={"code": error.code, "message": hindsight_service.message_for(error.code), "memory_status": error.code},
    )


@router.get("/status")
async def get_memory_status():
    """Check credentials, network access, and the configured existing bank."""
    return {"status": "disabled_for_multi_user_isolation", "configured": False,
            "message": "Shared Hindsight memory is disabled until tenant isolation is available."}


@router.get("/recall")
async def recall_memories(
    flower_name: str = Query(min_length=2, max_length=80),
    initial_bloom_stage: str = Query(default="", max_length=40),
    handling_conditions: str = Query(default="", max_length=500),
    event_date: str = Query(default="", max_length=10),
    desired_bloom_stage: str = Query(default="", max_length=40),
):
    query_parts = [f"Historical bloom batch experiences for {flower_name.strip()}"]
    if initial_bloom_stage.strip():
        query_parts.append(f"starting at {initial_bloom_stage.strip()} bloom stage")
    if handling_conditions.strip():
        query_parts.append(f"handled under these conditions: {handling_conditions.strip()}")
    if desired_bloom_stage.strip():
        query_parts.append(f"for a target scenario seeking {desired_bloom_stage.strip()} bloom")
    if event_date.strip():
        query_parts.append(f"by {event_date.strip()}")
    query = "; ".join(query_parts)
    raise HTTPException(503, "Shared Hindsight memory is disabled until tenant isolation is available.")
    recalled_ids = {str(batch_id) for item in memories for batch_id in item["batch_ids"]}
    synthetic_ids = set()
    if recalled_ids:
        with connect() as db:
            rows = db.execute(
                f"SELECT id FROM batches WHERE is_synthetic=1 AND CAST(id AS TEXT) IN ({','.join('?' for _ in recalled_ids)})",
                tuple(recalled_ids),
            ).fetchall()
        synthetic_ids = {str(row["id"]) for row in rows}
    for item in memories:
        item["is_synthetic"] = (
            item["text"].startswith("ILLUSTRATIVE SYNTHETIC EXPERIENCE")
            or any(batch_id in synthetic_ids for batch_id in item["batch_ids"])
        )
    return {"query": query, "memories": memories, "memory_status": "connected"}


@router.post("/reflect")
async def reflect_on_memories(payload: MemoryReflectRequest):
    raise HTTPException(503, "Shared Hindsight memory is disabled until tenant isolation is available.")
    query = (
        f"{payload.query.strip()} Summarize the relevant recorded flower-batch experiences and what happened. "
        "State the limits of the historical evidence, distinguish recorded outcomes from uncertain estimates, "
        "and do not claim that past results guarantee a future bloom time."
    )
    try:
        result = await hindsight_service.reflect(query=query, context=payload.context)
    except HindsightOperationError as exc:
        _raise_memory_error(exc)
    return {**result, "memory_status": "connected"}
