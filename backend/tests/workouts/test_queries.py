from dataclasses import replace
from datetime import date, timedelta

import pytest

from app.workouts.domain.errors import WorkoutNotFound
from app.workouts.domain.values import WorkoutStatus
from app.workouts.ports import DayStats
from app.workouts.queries import GetWorkout, ListDailyStats, ListWorkouts
from tests.fakes import InMemoryStatsReadModel, InMemoryWorkoutRepository
from tests.workouts.factories import make_workout

USER_ID = 1
OTHER_USER_ID = 2


async def test_get_workout_returns_users_workout() -> None:
    workout = make_workout(USER_ID, WorkoutStatus.ACTIVE)

    result = await GetWorkout(InMemoryWorkoutRepository([workout])).execute(
        user_id=USER_ID, workout_id=workout.id
    )

    assert result == workout


async def test_get_workout_fails_when_workout_does_not_exist() -> None:
    with pytest.raises(WorkoutNotFound):
        await GetWorkout(InMemoryWorkoutRepository()).execute(user_id=USER_ID, workout_id=1)


async def test_get_workout_fails_when_workout_belongs_to_other_user() -> None:
    workout = make_workout(OTHER_USER_ID, WorkoutStatus.ACTIVE)

    with pytest.raises(WorkoutNotFound):
        await GetWorkout(InMemoryWorkoutRepository([workout])).execute(
            user_id=USER_ID, workout_id=workout.id
        )


async def test_list_workouts_returns_own_workouts_newest_first() -> None:
    older = make_workout(USER_ID, WorkoutStatus.FINISHED)
    newer = replace(older, id=2, started_at=older.started_at + timedelta(hours=1))
    other = replace(make_workout(OTHER_USER_ID, WorkoutStatus.ACTIVE), id=3)

    result = await ListWorkouts(InMemoryWorkoutRepository([older, other, newer])).execute(user_id=USER_ID)

    assert result == [newer, older]


async def test_list_daily_stats_returns_own_days_newest_first() -> None:
    stats = InMemoryStatsReadModel()
    await stats.add_to_day(USER_ID, date(2026, 1, 1), points=10, kcal=40, active_seconds=600)
    await stats.add_to_day(USER_ID, date(2026, 1, 2), points=30, kcal=110, active_seconds=600)
    await stats.add_to_day(OTHER_USER_ID, date(2026, 1, 3), points=5, kcal=20, active_seconds=300)

    result = await ListDailyStats(stats).execute(user_id=USER_ID)

    assert result == [
        DayStats(day=date(2026, 1, 2), points=30, kcal=110, active_seconds=600),
        DayStats(day=date(2026, 1, 1), points=10, kcal=40, active_seconds=600),
    ]


async def test_list_workouts_for_day_returns_finished_workouts_by_finish_day() -> None:
    finished = make_workout(USER_ID, WorkoutStatus.FINISHED)
    crossed_midnight = replace(
        finished,
        id=2,
        started_at=finished.started_at - timedelta(days=1),
        finished_at=finished.started_at.replace(hour=0, minute=10),
    )
    finished_next_day = replace(finished, id=3, finished_at=finished.started_at + timedelta(days=1))
    ongoing = replace(make_workout(USER_ID, WorkoutStatus.ACTIVE), id=4)
    other_user = replace(make_workout(OTHER_USER_ID, WorkoutStatus.FINISHED), id=5)
    repository = InMemoryWorkoutRepository(
        [finished, crossed_midnight, finished_next_day, ongoing, other_user]
    )

    result = await ListWorkouts(repository).execute(user_id=USER_ID, day=date(2026, 1, 1))

    assert result == [finished, crossed_midnight]
