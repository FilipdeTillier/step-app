from datetime import timedelta

import pytest

from app.workouts.domain.errors import InvalidWorkoutTransition, SpeedNotSupported
from app.workouts.domain.rules import MAX_WORKOUT_DURATION, kcal_per_minute
from app.workouts.domain.values import WorkoutCategory, WorkoutStatus
from app.workouts.domain.workout import ensure_speed_allowed
from tests.workouts.factories import NOW, make_workout

USER_ID = 1


def test_finish_active_workout_adds_time_since_last_resume() -> None:
    workout = make_workout(USER_ID, WorkoutStatus.ACTIVE, category="run", active_seconds=120)
    finished_at = NOW + timedelta(minutes=10)

    workout.finish(finished_at)

    assert workout.status == WorkoutStatus.FINISHED
    assert workout.finished_at == finished_at
    assert workout.last_resumed_at is None
    assert workout.active_seconds == 720
    assert workout.points == 12 * 3
    assert workout.kcal == 12 * 11


def test_finish_paused_workout_does_not_add_time() -> None:
    workout = make_workout(USER_ID, WorkoutStatus.PAUSED, category="walk", active_seconds=600)

    workout.finish(NOW + timedelta(hours=5))

    assert workout.status == WorkoutStatus.FINISHED
    assert workout.active_seconds == 600
    assert workout.points == 10
    assert workout.kcal == 40


def test_finish_counts_only_full_minutes() -> None:
    workout = make_workout(USER_ID, WorkoutStatus.ACTIVE, category="run")

    workout.finish(NOW + timedelta(seconds=119))

    assert workout.active_seconds == 119
    assert workout.points == 3
    assert workout.kcal == 11


def test_finish_under_one_minute_gives_zero_points() -> None:
    workout = make_workout(USER_ID, WorkoutStatus.ACTIVE)

    workout.finish(NOW + timedelta(seconds=59))

    assert workout.points == 0
    assert workout.kcal == 0


@pytest.mark.parametrize(
    ("category", "points", "kcal"),
    [("walk", 10, 40), ("run", 30, 110), ("bike", 20, 80), ("gym", 20, 60)],
)
def test_finish_uses_category_rates(category: WorkoutCategory, points: int, kcal: int) -> None:
    workout = make_workout(USER_ID, WorkoutStatus.ACTIVE, category=category)

    workout.finish(NOW + timedelta(minutes=10))

    assert workout.points == points
    assert workout.kcal == kcal


def test_finish_already_finished_workout_is_rejected() -> None:
    workout = make_workout(USER_ID, WorkoutStatus.FINISHED)

    with pytest.raises(InvalidWorkoutTransition):
        workout.finish(NOW + timedelta(minutes=10))


@pytest.mark.parametrize(
    ("category", "speed_kmh", "expected"),
    [
        ("walk", None, 4),
        ("walk", 3.9, 3),
        ("walk", 4, 4),
        ("walk", 6, 5),
        ("run", 7.5, 9),
        ("run", 10, 11),
        ("run", 11, 14),
        ("bike", 15, 6),
        ("bike", 20, 8),
        ("bike", 30, 11),
        ("gym", None, 6),
    ],
)
def test_kcal_per_minute_depends_on_speed_band(
    category: WorkoutCategory, speed_kmh: float | None, expected: int
) -> None:
    assert kcal_per_minute(category, speed_kmh) == expected


def test_finish_with_speed_uses_speed_band_for_kcal_but_not_for_points() -> None:
    workout = make_workout(USER_ID, WorkoutStatus.ACTIVE, category="run", speed_kmh=12)

    workout.finish(NOW + timedelta(minutes=10))

    assert workout.kcal == 10 * 14
    assert workout.points == 10 * 3


def test_speed_is_not_allowed_for_gym() -> None:
    with pytest.raises(SpeedNotSupported):
        ensure_speed_allowed("gym", 10)


def test_gym_without_speed_is_allowed() -> None:
    ensure_speed_allowed("gym", None)


@pytest.mark.parametrize(
    ("duration", "expected"),
    [(MAX_WORKOUT_DURATION - timedelta(seconds=1), False), (MAX_WORKOUT_DURATION, True)],
    ids=["just-under-limit", "exactly-12h"],
)
def test_workout_expires_at_max_duration(duration: timedelta, expected: bool) -> None:
    workout = make_workout(USER_ID, WorkoutStatus.ACTIVE)

    assert workout.is_expired(NOW + duration) is expected


@pytest.mark.parametrize("status", [WorkoutStatus.ACTIVE, WorkoutStatus.PAUSED])
def test_cancel_clears_result_and_timestamps(status: WorkoutStatus) -> None:
    workout = make_workout(USER_ID, status, active_seconds=600)

    workout.cancel()

    assert workout.status == WorkoutStatus.CANCELLED
    assert workout.points == 0
    assert workout.kcal == 0
    assert workout.finished_at is None
    assert workout.last_resumed_at is None


@pytest.mark.parametrize("status", [WorkoutStatus.FINISHED, WorkoutStatus.CANCELLED])
def test_cancel_closed_workout_is_rejected(status: WorkoutStatus) -> None:
    with pytest.raises(InvalidWorkoutTransition):
        make_workout(USER_ID, status).cancel()


def test_finish_cancelled_workout_is_rejected() -> None:
    with pytest.raises(InvalidWorkoutTransition):
        make_workout(USER_ID, WorkoutStatus.CANCELLED).finish(NOW)
