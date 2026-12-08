from datetime import UTC, datetime

from app.workouts.domain.values import WorkoutCategory, WorkoutStatus
from app.workouts.domain.workout import Workout

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


def make_workout(
    user_id: int,
    status: WorkoutStatus,
    category: WorkoutCategory = "run",
    active_seconds: int = 0,
    workout_id: int = 1,
    speed_kmh: float | None = None,
    plan_id: int | None = None,
) -> Workout:
    return Workout(
        id=workout_id,
        user_id=user_id,
        category=category,
        status=status,
        started_at=NOW,
        last_resumed_at=NOW if status == WorkoutStatus.ACTIVE else None,
        active_seconds=active_seconds,
        points=0,
        kcal=0,
        finished_at=NOW if status == WorkoutStatus.FINISHED else None,
        speed_kmh=speed_kmh,
        plan_id=plan_id,
    )
