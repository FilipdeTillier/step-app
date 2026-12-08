from typing import cast

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.plans.plan import Plan, PlanExercise
from app.plans.postgres.models import PlanExerciseRow, WorkoutPlanRow
from app.shared.exercises import Exercise


class PostgresPlanRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, user_id: int, name: str, exercises: list[PlanExercise]) -> Plan:
        row = WorkoutPlanRow(
            user_id=user_id,
            name=name,
            exercises=[
                PlanExerciseRow(
                    exercise=item.exercise,
                    position=position,
                    target_sets=item.target_sets,
                    target_reps=item.target_reps,
                    target_weight_kg=item.target_weight_kg,
                )
                for position, item in enumerate(exercises, start=1)
            ],
        )
        self._session.add(row)
        await self._session.commit()
        return _to_plan(row)

    async def list_for_user(self, user_id: int) -> list[Plan]:
        stmt = (
            select(WorkoutPlanRow)
            .where(WorkoutPlanRow.user_id == user_id)
            .order_by(WorkoutPlanRow.id.desc())
        )
        result = await self._session.execute(stmt)
        return [_to_plan(row) for row in result.scalars()]

    async def get_for_user(self, plan_id: int, user_id: int) -> Plan | None:
        stmt = select(WorkoutPlanRow).where(
            WorkoutPlanRow.id == plan_id, WorkoutPlanRow.user_id == user_id
        )
        result = await self._session.execute(stmt)
        row = result.scalar_one_or_none()
        return _to_plan(row) if row is not None else None

    async def delete_for_user(self, plan_id: int, user_id: int) -> bool:
        stmt = (
            delete(WorkoutPlanRow)
            .where(WorkoutPlanRow.id == plan_id, WorkoutPlanRow.user_id == user_id)
            .returning(WorkoutPlanRow.id)
            .execution_options(synchronize_session=False)
        )
        result = await self._session.execute(stmt)
        deleted = result.scalar_one_or_none() is not None
        await self._session.commit()
        return deleted


def _to_plan(row: WorkoutPlanRow) -> Plan:
    return Plan(
        id=row.id,
        user_id=row.user_id,
        name=row.name,
        exercises=[
            PlanExercise(
                exercise=cast(Exercise, item.exercise),
                target_sets=item.target_sets,
                target_reps=item.target_reps,
                target_weight_kg=item.target_weight_kg,
            )
            for item in row.exercises
        ],
        created_at=row.created_at,
    )
