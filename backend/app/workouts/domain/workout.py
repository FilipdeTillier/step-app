from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.shared.exercises import Exercise
from app.workouts.domain.errors import (
    InvalidWorkoutTransition,
    PlanNotSupported,
    SetsNotSupported,
    SpeedNotSupported,
    WorkoutNotInProgress,
)
from app.workouts.domain.rules import (
    KCAL_SPEED_BANDS,
    MAX_WORKOUT_DURATION,
    POINTS_PER_MINUTE,
    kcal_per_minute,
)
from app.workouts.domain.sets import WorkoutSet, next_set_number
from app.workouts.domain.values import WorkoutCategory, WorkoutStatus


@dataclass
class Workout:
    id: int
    user_id: int
    category: WorkoutCategory
    status: WorkoutStatus
    started_at: datetime
    last_resumed_at: datetime | None
    active_seconds: int
    points: int
    kcal: int
    finished_at: datetime | None
    speed_kmh: float | None
    plan_id: int | None = None

    @property
    def is_finished(self) -> bool:
        return self.status == WorkoutStatus.FINISHED

    @property
    def is_cancelled(self) -> bool:
        return self.status == WorkoutStatus.CANCELLED

    def is_expired(self, now: datetime) -> bool:
        return now - self.started_at >= MAX_WORKOUT_DURATION

    def finish(self, now: datetime) -> None:
        if self.is_finished or self.is_cancelled:
            raise InvalidWorkoutTransition(self.id, self.status, "finish")
        if self.status == WorkoutStatus.ACTIVE:
            self.active_seconds += self._seconds_since_resume(now)
        active_minutes = self.active_seconds // 60
        self.points = active_minutes * POINTS_PER_MINUTE[self.category]
        self.kcal = active_minutes * kcal_per_minute(self.category, self.speed_kmh)
        self.status = WorkoutStatus.FINISHED
        self.finished_at = now
        self.last_resumed_at = None

    def cancel(self) -> None:
        if self.is_finished or self.is_cancelled:
            raise InvalidWorkoutTransition(self.id, self.status, "cancel")
        self.points = 0
        self.kcal = 0
        self.status = WorkoutStatus.CANCELLED
        self.finished_at = None
        self.last_resumed_at = None

    def log_set(
        self, logged_sets: list[WorkoutSet], exercise: Exercise, reps: int, weight_kg: Decimal
    ) -> WorkoutSet:
        if self.category != "gym":
            raise SetsNotSupported(self.category)
        if self.is_finished or self.is_cancelled:
            raise WorkoutNotInProgress(self.id, self.status)
        return WorkoutSet(
            workout_id=self.id,
            exercise=exercise,
            set_number=next_set_number(logged_sets, exercise),
            reps=reps,
            weight_kg=weight_kg,
        )

    def _seconds_since_resume(self, now: datetime) -> int:
        if self.last_resumed_at is None:
            raise InvalidWorkoutTransition(self.id, self.status, "measure time of")
        return max(0, int((now - self.last_resumed_at).total_seconds()))


def ensure_speed_allowed(category: WorkoutCategory, speed_kmh: float | None) -> None:
    if speed_kmh is not None and category not in KCAL_SPEED_BANDS:
        raise SpeedNotSupported(category)


def ensure_plan_allowed(category: WorkoutCategory, plan_id: int | None) -> None:
    if plan_id is not None and category != "gym":
        raise PlanNotSupported(category)
