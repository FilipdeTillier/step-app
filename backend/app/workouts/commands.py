from datetime import UTC, datetime
from decimal import Decimal

from app.shared.exercises import Exercise
from app.workouts.domain.errors import PlanNotFound, WorkoutAlreadyInProgress, WorkoutNotFound
from app.workouts.domain.rules import MAX_WORKOUT_DURATION, WORKOUT_FINISHED_REASON, stats_day
from app.workouts.domain.sets import WorkoutSet
from app.workouts.domain.values import WorkoutCategory
from app.workouts.domain.workout import Workout, ensure_plan_allowed, ensure_speed_allowed
from app.workouts.ports import (
    Clock,
    PlanLookup,
    PointsLedger,
    StatsReadModel,
    UnitOfWork,
    WorkoutRepository,
    WorkoutSetRepository,
)


class StartWorkout:
    def __init__(self, workouts: WorkoutRepository, plans: PlanLookup, uow: UnitOfWork) -> None:
        self._workouts = workouts
        self._plans = plans
        self._uow = uow

    async def execute(
        self,
        user_id: int,
        category: WorkoutCategory,
        speed_kmh: float | None = None,
        plan_id: int | None = None,
    ) -> Workout:
        ensure_speed_allowed(category, speed_kmh)
        ensure_plan_allowed(category, plan_id)
        if plan_id is not None and not await self._plans.exists_for_user(plan_id, user_id):
            raise PlanNotFound(plan_id)
        if await self._workouts.get_ongoing_for_user(user_id) is not None:
            raise WorkoutAlreadyInProgress(user_id)
        workout = await self._workouts.add(
            user_id, category, started_at=datetime.now(UTC), speed_kmh=speed_kmh, plan_id=plan_id
        )
        await self._uow.commit()
        return workout


class LogSet:
    def __init__(self, workouts: WorkoutRepository, sets: WorkoutSetRepository, uow: UnitOfWork) -> None:
        self._workouts = workouts
        self._sets = sets
        self._uow = uow

    async def execute(
        self, user_id: int, workout_id: int, exercise: Exercise, reps: int, weight_kg: Decimal
    ) -> WorkoutSet:
        workout = await self._workouts.get_for_user_for_update(workout_id, user_id)
        if workout is None:
            raise WorkoutNotFound(workout_id)
        logged_sets = await self._sets.list_for_workout(workout_id)
        workout_set = workout.log_set(logged_sets, exercise, reps, weight_kg)
        await self._sets.add(workout_set)
        await self._uow.commit()
        return workout_set


class FinishWorkout:
    def __init__(
        self,
        workouts: WorkoutRepository,
        ledger: PointsLedger,
        stats: StatsReadModel,
        uow: UnitOfWork,
        clock: Clock,
    ) -> None:
        self._workouts = workouts
        self._ledger = ledger
        self._stats = stats
        self._uow = uow
        self._clock = clock

    async def execute(self, user_id: int, workout_id: int) -> Workout:
        workout = await self._workouts.get_for_user_for_update(workout_id, user_id)
        if workout is None:
            raise WorkoutNotFound(workout_id)
        if workout.is_finished or workout.is_cancelled:
            return workout

        now = self._clock()
        if workout.is_expired(now):
            workout.cancel()
            await self._workouts.save(workout)
            await self._uow.commit()
            return workout

        workout.finish(now)
        await self._workouts.save(workout)
        if workout.points > 0:
            await self._ledger.append(
                user_id=user_id,
                amount=workout.points,
                reason=WORKOUT_FINISHED_REASON,
                reference_id=workout.id,
            )
        await self._stats.add_to_day(
            user_id=user_id,
            day=stats_day(now),
            points=workout.points,
            kcal=workout.kcal,
            active_seconds=workout.active_seconds,
        )
        await self._uow.commit()
        return workout


class CancelExpiredWorkouts:
    def __init__(self, workouts: WorkoutRepository, uow: UnitOfWork, clock: Clock) -> None:
        self._workouts = workouts
        self._uow = uow
        self._clock = clock

    async def execute(self) -> int:
        started_until = self._clock() - MAX_WORKOUT_DURATION
        expired = await self._workouts.list_expired_for_update(started_until)
        for workout in expired:
            workout.cancel()
            await self._workouts.save(workout)
        await self._uow.commit()
        return len(expired)
