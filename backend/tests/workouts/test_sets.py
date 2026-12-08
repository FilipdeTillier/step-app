from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

import pytest

from app.shared.exercises import Exercise
from app.workouts.commands import LogSet, StartWorkout
from app.workouts.domain.errors import (
    PlanNotFound,
    PlanNotSupported,
    SetsNotSupported,
    WorkoutNotFound,
    WorkoutNotInProgress,
)
from app.workouts.domain.sets import ExerciseTotals, WorkoutSet
from app.workouts.domain.values import WorkoutCategory, WorkoutStatus
from app.workouts.domain.workout import Workout
from app.workouts.queries import GetWorkoutSummary
from tests.fakes import (
    FakeUnitOfWork,
    InMemoryPlanLookup,
    InMemoryWorkoutRepository,
    InMemoryWorkoutSetRepository,
)
from tests.workouts.factories import NOW, make_workout

USER_ID = 1
OTHER_USER_ID = 2
PLAN_ID = 7


def make_set(
    workout_id: int = 1,
    exercise: Exercise = "squat",
    set_number: int = 1,
    reps: int = 5,
    weight_kg: str = "100",
) -> WorkoutSet:
    return WorkoutSet(workout_id, exercise, set_number, reps, Decimal(weight_kg))


def finished_workout(
    workout_id: int, days_ago: int, user_id: int = USER_ID, plan_id: int = PLAN_ID
) -> Workout:
    finished_at = NOW - timedelta(days=days_ago)
    return replace(
        make_workout(user_id, WorkoutStatus.FINISHED, "gym", workout_id=workout_id, plan_id=plan_id),
        started_at=finished_at - timedelta(hours=1),
        finished_at=finished_at,
    )


@pytest.mark.parametrize("status", [WorkoutStatus.ACTIVE, WorkoutStatus.PAUSED])
def test_log_set_numbers_sets_per_exercise(status: WorkoutStatus) -> None:
    workout = make_workout(USER_ID, status, "gym")
    logged = [make_set(set_number=1), make_set(set_number=2), make_set(exercise="dip")]

    assert workout.log_set(logged, "squat", 5, Decimal("100")).set_number == 3
    assert workout.log_set(logged, "dip", 5, Decimal("0")).set_number == 2
    assert workout.log_set(logged, "lunge", 5, Decimal("20")).set_number == 1


@pytest.mark.parametrize("category", ["walk", "run", "bike"])
def test_log_set_requires_gym_category(category: WorkoutCategory) -> None:
    workout = make_workout(USER_ID, WorkoutStatus.ACTIVE, category)

    with pytest.raises(SetsNotSupported):
        workout.log_set([], "squat", 5, Decimal("100"))


@pytest.mark.parametrize("status", [WorkoutStatus.FINISHED, WorkoutStatus.CANCELLED])
def test_log_set_requires_workout_in_progress(status: WorkoutStatus) -> None:
    workout = make_workout(USER_ID, status, "gym")

    with pytest.raises(WorkoutNotInProgress):
        workout.log_set([], "squat", 5, Decimal("100"))


async def test_log_set_saves_set_and_commits() -> None:
    workouts = InMemoryWorkoutRepository([make_workout(USER_ID, WorkoutStatus.ACTIVE, "gym")])
    sets = InMemoryWorkoutSetRepository([make_set()])
    uow = FakeUnitOfWork()

    logged = await LogSet(workouts, sets, uow).execute(USER_ID, 1, "squat", 5, Decimal("102.5"))

    assert logged == make_set(set_number=2, weight_kg="102.5")
    assert sets.sets[-1] == logged
    assert uow.committed


async def test_log_set_fails_for_other_users_workout() -> None:
    workouts = InMemoryWorkoutRepository([make_workout(OTHER_USER_ID, WorkoutStatus.ACTIVE, "gym")])
    sets = InMemoryWorkoutSetRepository()
    uow = FakeUnitOfWork()

    with pytest.raises(WorkoutNotFound):
        await LogSet(workouts, sets, uow).execute(USER_ID, 1, "squat", 5, Decimal("100"))

    assert sets.sets == []
    assert not uow.committed


async def test_start_gym_workout_saves_own_plan() -> None:
    plans = InMemoryPlanLookup({PLAN_ID: USER_ID})

    workout = await StartWorkout(InMemoryWorkoutRepository(), plans, FakeUnitOfWork()).execute(
        USER_ID, "gym", plan_id=PLAN_ID
    )

    assert workout.plan_id == PLAN_ID


@pytest.mark.parametrize("owners", [{}, {PLAN_ID: OTHER_USER_ID}])
async def test_start_workout_fails_for_missing_or_foreign_plan(owners: dict[int, int]) -> None:
    workouts = InMemoryWorkoutRepository()

    with pytest.raises(PlanNotFound):
        await StartWorkout(workouts, InMemoryPlanLookup(owners), FakeUnitOfWork()).execute(
            USER_ID, "gym", plan_id=PLAN_ID
        )

    assert workouts.workouts == []


async def test_start_workout_with_plan_requires_gym() -> None:
    plans = InMemoryPlanLookup({PLAN_ID: USER_ID})

    with pytest.raises(PlanNotSupported):
        await StartWorkout(InMemoryWorkoutRepository(), plans, FakeUnitOfWork()).execute(
            USER_ID, "run", plan_id=PLAN_ID
        )


async def test_summary_compares_with_latest_previous_workout_with_same_plan() -> None:
    workouts = InMemoryWorkoutRepository(
        [
            finished_workout(1, days_ago=9),
            finished_workout(2, days_ago=5),
            finished_workout(3, days_ago=2, plan_id=PLAN_ID + 1),
            finished_workout(4, days_ago=1, user_id=OTHER_USER_ID),
            make_workout(USER_ID, WorkoutStatus.ACTIVE, "gym", workout_id=5, plan_id=PLAN_ID),
        ]
    )
    sets = InMemoryWorkoutSetRepository(
        [
            *(make_set(workout_id=other, weight_kg="300") for other in (1, 3, 4)),
            make_set(workout_id=2, reps=5, weight_kg="100"),
            make_set(workout_id=5, reps=5, weight_kg="102.5"),
            make_set(workout_id=5, set_number=2, reps=3, weight_kg="110"),
            make_set(workout_id=5, exercise="dip", reps=10, weight_kg="0"),
        ]
    )

    squat, dip = await GetWorkoutSummary(workouts, sets).execute(USER_ID, 5)

    assert squat.exercise == "squat"
    assert squat.current == ExerciseTotals(2, 8, Decimal("842.5"), Decimal("110"))
    assert squat.previous == ExerciseTotals(1, 5, Decimal("500"), Decimal("100"))
    assert dip.current == ExerciseTotals(1, 10, Decimal("0"), Decimal("0"))
    assert dip.previous is None


async def test_summary_of_older_workout_ignores_later_workouts() -> None:
    workouts = InMemoryWorkoutRepository([finished_workout(1, days_ago=9), finished_workout(2, days_ago=5)])
    sets = InMemoryWorkoutSetRepository([make_set(workout_id=1), make_set(workout_id=2)])

    [squat] = await GetWorkoutSummary(workouts, sets).execute(USER_ID, 1)

    assert squat.previous is None


async def test_summary_without_plan_has_no_previous() -> None:
    current = make_workout(USER_ID, WorkoutStatus.ACTIVE, "gym", workout_id=2)
    workouts = InMemoryWorkoutRepository([finished_workout(1, days_ago=1), current])
    sets = InMemoryWorkoutSetRepository([make_set(workout_id=1), make_set(workout_id=2)])

    [squat] = await GetWorkoutSummary(workouts, sets).execute(USER_ID, 2)

    assert squat.previous is None
