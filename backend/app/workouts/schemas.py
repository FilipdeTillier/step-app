from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.shared.exercises import Exercise
from app.workouts.domain.rules import MAX_SPEED_KMH
from app.workouts.domain.sets import ExerciseSummary, ExerciseTotals, WorkoutSet
from app.workouts.domain.values import WorkoutCategory, WorkoutStatus
from app.workouts.domain.workout import Workout
from app.workouts.ports import DayStats


class StartWorkoutRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: WorkoutCategory
    speed_kmh: float | None = Field(default=None, gt=0, le=MAX_SPEED_KMH)
    plan_id: int | None = None


class WorkoutResponse(BaseModel):
    id: int
    category: WorkoutCategory
    status: WorkoutStatus
    started_at: datetime
    last_resumed_at: datetime | None
    active_seconds: int
    points: int
    kcal: int
    finished_at: datetime | None
    speed_kmh: float | None
    plan_id: int | None

    @classmethod
    def from_domain(cls, workout: Workout) -> "WorkoutResponse":
        return cls(
            id=workout.id,
            category=workout.category,
            status=workout.status,
            started_at=workout.started_at,
            last_resumed_at=workout.last_resumed_at,
            active_seconds=workout.active_seconds,
            points=workout.points,
            kcal=workout.kcal,
            finished_at=workout.finished_at,
            speed_kmh=workout.speed_kmh,
            plan_id=workout.plan_id,
        )


class DayStatsResponse(BaseModel):
    day: date
    points: int
    kcal: int
    active_seconds: int

    @classmethod
    def from_read_model(cls, stats: DayStats) -> "DayStatsResponse":
        return cls(
            day=stats.day,
            points=stats.points,
            kcal=stats.kcal,
            active_seconds=stats.active_seconds,
        )


class LogSetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    exercise: Exercise
    reps: int = Field(gt=0, le=1000)
    weight_kg: Decimal = Field(ge=0, max_digits=6, decimal_places=2)


class WorkoutSetResponse(BaseModel):
    exercise: Exercise
    set_number: int
    reps: int
    weight_kg: float

    @classmethod
    def from_domain(cls, workout_set: WorkoutSet) -> "WorkoutSetResponse":
        return cls(
            exercise=workout_set.exercise,
            set_number=workout_set.set_number,
            reps=workout_set.reps,
            weight_kg=float(workout_set.weight_kg),
        )


class ExerciseTotalsResponse(BaseModel):
    sets: int
    total_reps: int
    volume_kg: float
    max_weight_kg: float

    @classmethod
    def from_domain(cls, totals: ExerciseTotals) -> "ExerciseTotalsResponse":
        return cls(
            sets=totals.sets,
            total_reps=totals.total_reps,
            volume_kg=float(totals.volume_kg),
            max_weight_kg=float(totals.max_weight_kg),
        )


class ExerciseSummaryResponse(BaseModel):
    exercise: Exercise
    current: ExerciseTotalsResponse
    previous: ExerciseTotalsResponse | None

    @classmethod
    def from_domain(cls, summary: ExerciseSummary) -> "ExerciseSummaryResponse":
        return cls(
            exercise=summary.exercise,
            current=ExerciseTotalsResponse.from_domain(summary.current),
            previous=(
                ExerciseTotalsResponse.from_domain(summary.previous)
                if summary.previous is not None
                else None
            ),
        )
