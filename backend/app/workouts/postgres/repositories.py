from datetime import date, datetime
from typing import cast

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.plans.postgres.models import WorkoutPlanRow
from app.shared.exercises import Exercise
from app.workouts.domain.errors import PlanNotFound, WorkoutAlreadyInProgress
from app.workouts.domain.sets import WorkoutSet
from app.workouts.domain.values import WorkoutCategory, WorkoutStatus
from app.workouts.domain.workout import Workout
from app.workouts.ports import DayStats
from app.workouts.postgres.models import PointsLedgerEntry, UserDailyStats, WorkoutSetRow
from app.workouts.postgres.models import Workout as WorkoutRow

ONGOING_STATUSES = (WorkoutStatus.ACTIVE, WorkoutStatus.PAUSED)


class PostgresWorkoutRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_ongoing_for_user(self, user_id: int) -> Workout | None:
        stmt = select(WorkoutRow).where(
            WorkoutRow.user_id == user_id,
            WorkoutRow.status.in_(ONGOING_STATUSES),
        )
        result = await self._session.execute(stmt)
        row = result.scalar_one_or_none()
        return _to_domain(row) if row is not None else None

    async def get_for_user(self, workout_id: int, user_id: int) -> Workout | None:
        stmt = select(WorkoutRow).where(WorkoutRow.id == workout_id, WorkoutRow.user_id == user_id)
        result = await self._session.execute(stmt)
        row = result.scalar_one_or_none()
        return _to_domain(row) if row is not None else None

    async def get_for_user_for_update(self, workout_id: int, user_id: int) -> Workout | None:
        stmt = (
            select(WorkoutRow)
            .where(WorkoutRow.id == workout_id, WorkoutRow.user_id == user_id)
            .with_for_update()
        )
        result = await self._session.execute(stmt)
        row = result.scalar_one_or_none()
        return _to_domain(row) if row is not None else None

    async def list_expired_for_update(self, started_until: datetime) -> list[Workout]:
        stmt = (
            select(WorkoutRow)
            .where(
                WorkoutRow.status.in_(ONGOING_STATUSES),
                WorkoutRow.started_at <= started_until,
            )
            .with_for_update(skip_locked=True)
        )
        result = await self._session.execute(stmt)
        return [_to_domain(row) for row in result.scalars()]

    async def list_for_user(self, user_id: int) -> list[Workout]:
        stmt = (
            select(WorkoutRow)
            .where(WorkoutRow.user_id == user_id)
            .order_by(WorkoutRow.started_at.desc())
        )
        result = await self._session.execute(stmt)
        return [_to_domain(row) for row in result.scalars()]

    async def list_finished_for_user_between(
        self, user_id: int, finished_from: datetime, finished_to: datetime
    ) -> list[Workout]:
        stmt = (
            select(WorkoutRow)
            .where(
                WorkoutRow.user_id == user_id,
                WorkoutRow.status == WorkoutStatus.FINISHED,
                WorkoutRow.finished_at >= finished_from,
                WorkoutRow.finished_at < finished_to,
            )
            .order_by(WorkoutRow.finished_at.desc())
        )
        result = await self._session.execute(stmt)
        return [_to_domain(row) for row in result.scalars()]

    async def get_previous_finished_with_plan(
        self, user_id: int, plan_id: int, finished_before: datetime
    ) -> Workout | None:
        stmt = (
            select(WorkoutRow)
            .where(
                WorkoutRow.user_id == user_id,
                WorkoutRow.plan_id == plan_id,
                WorkoutRow.status == WorkoutStatus.FINISHED,
                WorkoutRow.finished_at < finished_before,
            )
            .order_by(WorkoutRow.finished_at.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        row = result.scalar_one_or_none()
        return _to_domain(row) if row is not None else None

    async def add(
        self,
        user_id: int,
        category: WorkoutCategory,
        started_at: datetime,
        speed_kmh: float | None,
        plan_id: int | None,
    ) -> Workout:
        row = WorkoutRow(
            user_id=user_id,
            category=category,
            speed_kmh=speed_kmh,
            plan_id=plan_id,
            status=WorkoutStatus.ACTIVE,
            started_at=started_at,
            last_resumed_at=started_at,
        )
        self._session.add(row)
        try:
            await self._session.flush()
        except IntegrityError as e:
            if "one_active_workout_per_user" in str(e.orig):
                raise WorkoutAlreadyInProgress(user_id) from e
            if plan_id is not None and "fk_workouts_plan_id" in str(e.orig):
                raise PlanNotFound(plan_id) from e
            raise
        return _to_domain(row)

    async def save(self, workout: Workout) -> None:
        stmt = (
            update(WorkoutRow)
            .where(WorkoutRow.id == workout.id)
            .values(
                status=workout.status,
                last_resumed_at=workout.last_resumed_at,
                active_seconds=workout.active_seconds,
                points=workout.points,
                kcal=workout.kcal,
                finished_at=workout.finished_at,
            )
            .execution_options(synchronize_session=False)
        )
        await self._session.execute(stmt)


class PostgresWorkoutSetRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_for_workout(self, workout_id: int) -> list[WorkoutSet]:
        stmt = (
            select(WorkoutSetRow).where(WorkoutSetRow.workout_id == workout_id).order_by(WorkoutSetRow.id)
        )
        result = await self._session.execute(stmt)
        return [
            WorkoutSet(
                workout_id=row.workout_id,
                exercise=cast(Exercise, row.exercise),
                set_number=row.set_number,
                reps=row.reps,
                weight_kg=row.weight_kg,
            )
            for row in result.scalars()
        ]

    async def add(self, workout_set: WorkoutSet) -> None:
        self._session.add(
            WorkoutSetRow(
                workout_id=workout_set.workout_id,
                exercise=workout_set.exercise,
                set_number=workout_set.set_number,
                reps=workout_set.reps,
                weight_kg=workout_set.weight_kg,
            )
        )
        await self._session.flush()


class PostgresPlanLookup:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def exists_for_user(self, plan_id: int, user_id: int) -> bool:
        stmt = select(WorkoutPlanRow.id).where(
            WorkoutPlanRow.id == plan_id, WorkoutPlanRow.user_id == user_id
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none() is not None


class PostgresPointsLedger:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def append(self, user_id: int, amount: int, reason: str, reference_id: int | None) -> None:
        self._session.add(
            PointsLedgerEntry(user_id=user_id, amount=amount, reason=reason, reference_id=reference_id)
        )
        await self._session.flush()


class PostgresStatsReadModel:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add_to_day(
        self, user_id: int, day: date, points: int, kcal: int, active_seconds: int
    ) -> None:
        stmt = insert(UserDailyStats).values(
            user_id=user_id, day=day, points=points, kcal=kcal, active_seconds=active_seconds
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=[UserDailyStats.user_id, UserDailyStats.day],
            set_={
                "points": UserDailyStats.points + stmt.excluded.points,
                "kcal": UserDailyStats.kcal + stmt.excluded.kcal,
                "active_seconds": UserDailyStats.active_seconds + stmt.excluded.active_seconds,
            },
        )
        await self._session.execute(stmt)

    async def list_days_for_user(self, user_id: int) -> list[DayStats]:
        stmt = (
            select(UserDailyStats)
            .where(UserDailyStats.user_id == user_id)
            .order_by(UserDailyStats.day.desc())
        )
        result = await self._session.execute(stmt)
        return [
            DayStats(day=row.day, points=row.points, kcal=row.kcal, active_seconds=row.active_seconds)
            for row in result.scalars()
        ]


def _to_domain(row: WorkoutRow) -> Workout:
    return Workout(
        id=row.id,
        user_id=row.user_id,
        category=cast(WorkoutCategory, row.category),
        status=WorkoutStatus(row.status),
        started_at=row.started_at,
        last_resumed_at=row.last_resumed_at,
        active_seconds=row.active_seconds,
        points=row.points,
        kcal=row.kcal,
        finished_at=row.finished_at,
        speed_kmh=row.speed_kmh,
        plan_id=row.plan_id,
    )
