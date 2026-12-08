from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.plans.dependencies import get_plan_repository
from app.plans.postgres.repositories import PostgresPlanRepository
from app.plans.schemas import CreatePlanRequest, PlanResponse
from app.shared.auth import CurrentUserId

PlanRepositoryDep = Annotated[PostgresPlanRepository, Depends(get_plan_repository)]

router = APIRouter(prefix="/plans", tags=["plans"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_plan(
    body: CreatePlanRequest, user_id: CurrentUserId, plans: PlanRepositoryDep
) -> PlanResponse:
    plan = await plans.add(
        user_id=user_id,
        name=body.name,
        exercises=[item.to_plan_exercise() for item in body.exercises],
    )
    return PlanResponse.from_plan(plan)


@router.get("")
async def list_plans(user_id: CurrentUserId, plans: PlanRepositoryDep) -> list[PlanResponse]:
    return [PlanResponse.from_plan(plan) for plan in await plans.list_for_user(user_id)]


@router.get("/{plan_id}")
async def get_plan(plan_id: int, user_id: CurrentUserId, plans: PlanRepositoryDep) -> PlanResponse:
    plan = await plans.get_for_user(plan_id, user_id)
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found.")
    return PlanResponse.from_plan(plan)


@router.delete("/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_plan(plan_id: int, user_id: CurrentUserId, plans: PlanRepositoryDep) -> None:
    if not await plans.delete_for_user(plan_id, user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found.")
