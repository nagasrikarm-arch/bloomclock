from datetime import timedelta

from app.models.batch import PlanRequest, PlanResponse

# Unsupported starter heuristics only. These values are not validated research
# and must never be presented as accurate forecasts or confidence estimates.
OPENING_DAYS = {"rose": 3, "tulip": 2, "peony": 4, "ranunculus": 3, "lily": 4, "hydrangea": 2, "dahlia": 2, "carnation": 3}


def make_plan(request: PlanRequest) -> PlanResponse:
    flower = request.flower.strip()
    days = OPENING_DAYS.get(flower.casefold(), 3)
    if request.temperature_c < 16:
        days += 1
    elif request.temperature_c > 24:
        days = max(1, days - 1)
    return PlanResponse(
        flower=flower,
        event_date=request.event_date,
        start_conditioning_date=request.event_date - timedelta(days=days),
        estimated_opening_days=days,
        target_stage=request.target_stage,
        stem_count=request.stem_count,
        confidence="unvalidated_heuristic",
        rationale=(
            f"Unvalidated planning heuristic for {flower} at {request.temperature_c:g}\u00b0C. "
            "It is not scientifically validated and does not predict a guaranteed opening date. "
            "Check bud maturity daily and adjust for cultivar and storage conditions."
        ),
        limitations=[
            "The opening-day values are unvalidated heuristics, not scientific measurements.",
            "This estimate is not a probability, validated accuracy claim, or guarantee.",
            "Cultivar, harvest maturity, hydration, temperature, and storage can change opening time.",
        ],
    )
