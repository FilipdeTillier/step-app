from datetime import UTC, date, datetime, time, timedelta
from math import inf

from app.workouts.domain.values import WorkoutCategory

POINTS_PER_MINUTE: dict[WorkoutCategory, int] = {"walk": 1, "run": 3, "bike": 2, "gym": 2}
KCAL_PER_MINUTE: dict[WorkoutCategory, int] = {"walk": 4, "run": 11, "bike": 8, "gym": 6}

MAX_SPEED_KMH = 80

MAX_WORKOUT_DURATION = timedelta(hours=12)

KCAL_SPEED_BANDS: dict[WorkoutCategory, tuple[tuple[float, int], ...]] = {
    "walk": ((4, 3), (6, 4), (inf, 5)),
    "run": ((8, 9), (11, 11), (inf, 14)),
    "bike": ((16, 6), (22, 8), (inf, 11)),
}

WORKOUT_FINISHED_REASON = "WORKOUT_FINISHED"


def stats_day(moment: datetime) -> date:
    return moment.astimezone(UTC).date()


def stats_day_bounds(day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(day, time.min, tzinfo=UTC)
    return start, start + timedelta(days=1)


def kcal_per_minute(category: WorkoutCategory, speed_kmh: float | None) -> int:
    if speed_kmh is None or category not in KCAL_SPEED_BANDS:
        return KCAL_PER_MINUTE[category]
    return next(kcal for upper_limit, kcal in KCAL_SPEED_BANDS[category] if speed_kmh < upper_limit)
