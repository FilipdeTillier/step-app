from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from app.workouts.domain.sets import WorkoutSet
from app.workouts.domain.values import WorkoutCategory
from app.workouts.domain.workout import Workout

Clock = Callable[[], datetime]


class WorkoutRepository(Protocol):
    async def get_ongoing_for_user(self, user_id: int) -> Workout | None: ...

    async def get_for_user(self, workout_id: int, user_id: int) -> Workout | None: ...

    async def get_for_user_for_update(self, workout_id: int, user_id: int) -> Workout | None: ...

    async def list_expired_for_update(self, started_until: datetime) -> list[Workout]: ...

    async def list_for_user(self, user_id: int) -> list[Workout]: ...

    async def list_finished_for_user_between(
        self, user_id: int, finished_from: datetime, finished_to: datetime
    ) -> list[Workout]: ...

    async def get_previous_finished_with_plan(
        self, user_id: int, plan_id: int, finished_before: datetime
    ) -> Workout | None: ...

    async def add(
        self,
        user_id: int,
        category: WorkoutCategory,
        started_at: datetime,
        speed_kmh: float | None,
        plan_id: int | None,
    ) -> Workout: ...

    async def save(self, workout: Workout) -> None: ...


class WorkoutSetRepository(Protocol):
    async def list_for_workout(self, workout_id: int) -> list[WorkoutSet]: ...

    async def add(self, workout_set: WorkoutSet) -> None: ...


class PlanLookup(Protocol):
    async def exists_for_user(self, plan_id: int, user_id: int) -> bool: ...


class PointsLedger(Protocol):
    async def append(self, user_id: int, amount: int, reason: str, reference_id: int | None) -> None: ...


@dataclass(frozen=True)
class DayStats:
    day: date
    points: int
    kcal: int
    active_seconds: int


class StatsReadModel(Protocol):
    async def add_to_day(
        self, user_id: int, day: date, points: int, kcal: int, active_seconds: int
    ) -> None: ...

    async def list_days_for_user(self, user_id: int) -> list[DayStats]: ...


class UnitOfWork(Protocol):
    async def commit(self) -> None: ...
