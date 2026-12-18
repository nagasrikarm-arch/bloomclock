from datetime import date

from pydantic import BaseModel, Field


class PlanRequest(BaseModel):
    flower: str = Field(min_length=2, max_length=80)
    event_date: date
    target_stage: str = Field(default="event-ready", max_length=40)
    temperature_c: float = Field(default=20, ge=0, le=40)
    stem_count: int = Field(default=50, ge=1, le=100000)


class PlanResponse(BaseModel):
    flower: str
    event_date: date
    start_conditioning_date: date
    estimated_opening_days: int
    target_stage: str
    stem_count: int
    confidence: str = Field(description="Always unvalidated_heuristic; this is not a confidence estimate.")
    rationale: str
    limitations: list[str]
