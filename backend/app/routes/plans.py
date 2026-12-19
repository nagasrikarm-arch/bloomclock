from fastapi import APIRouter, Depends
from app.auth import current_user

from app.algorithms.opening import make_plan
from app.models.batch import PlanRequest, PlanResponse

router = APIRouter(tags=["planning"], dependencies=[Depends(current_user)])


@router.post("/plans", response_model=PlanResponse)
def create_plan(request: PlanRequest) -> PlanResponse:
    return make_plan(request)
