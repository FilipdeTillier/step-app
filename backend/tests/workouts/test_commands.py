from dataclasses import replace
from datetime import timedelta

import pytest

from app.workouts.commands import CancelExpiredWorkouts, FinishWorkout, StartWorkout
from app.workouts.domain.errors import SpeedNotSupported, WorkoutAlreadyInProgress, WorkoutNotFound
from app.workouts.domain.rules import MAX_WORKOUT_DURATION
from app.workouts.domain.values import WorkoutStatus
from tests.fakes import (
    DailyStats,
    FakeUnitOfWork,
    InMemoryPlanLookup,
    InMemoryPointsLedger,
    InMemoryStatsReadModel,
    InMemoryWorkoutRepository,
    LedgerEntry,
)
from tests.workouts.factories import NOW, make_workout

USER_ID = 1
OTHER_USER_ID = 2
FINISHED_AT = NOW + timedelta(minutes=10)


async def test_start_workout_creates_active_workout_and_commits() -> None:
    repo = InMemoryWorkoutRepository()
    uow = FakeUnitOfWork()

    workout = await StartWorkout(repo, InMemoryPlanLookup(), uow).execute(user_id=USER_ID, category="run")

    assert workout.user_id == USER_ID
    assert workout.category == "run"
    assert workout.status == WorkoutStatus.ACTIVE
    assert workout.last_resumed_at == workout.started_at
    assert repo.workouts == [workout]
    assert uow.committed


@pytest.mark.parametrize("status", [WorkoutStatus.ACTIVE, WorkoutStatus.PAUSED])
async def test_start_workout_fails_when_workout_in_progress(status: WorkoutStatus) -> None:
    repo = InMemoryWorkoutRepository([make_workout(USER_ID, status)])
    uow = FakeUnitOfWork()

    with pytest.raises(WorkoutAlreadyInProgress):
        await StartWorkout(repo, InMemoryPlanLookup(), uow).execute(user_id=USER_ID, category="run")

    assert len(repo.workouts) == 1
    assert not uow.committed


async def test_start_workout_ignores_finished_workouts() -> None:
    repo = InMemoryWorkoutRepository([make_workout(USER_ID, WorkoutStatus.FINISHED)])

    await StartWorkout(repo, InMemoryPlanLookup(), FakeUnitOfWork()).execute(user_id=USER_ID, category="run")

    assert len(repo.workouts) == 2


async def test_start_workout_ignores_other_users_workouts() -> None:
    repo = InMemoryWorkoutRepository([make_workout(OTHER_USER_ID, WorkoutStatus.ACTIVE)])

    await StartWorkout(repo, InMemoryPlanLookup(), FakeUnitOfWork()).execute(user_id=USER_ID, category="run")

    assert len(repo.workouts) == 2


def make_finish_workout(
    repo: InMemoryWorkoutRepository,
) -> tuple[FinishWorkout, InMemoryPointsLedger, InMemoryStatsReadModel, FakeUnitOfWork]:
    ledger = InMemoryPointsLedger()
    stats = InMemoryStatsReadModel()
    uow = FakeUnitOfWork()
    use_case = FinishWorkout(repo, ledger, stats, uow, clock=lambda: FINISHED_AT)
    return use_case, ledger, stats, uow


async def test_finish_workout_awards_points_updates_stats_and_commits() -> None:
    repo = InMemoryWorkoutRepository([make_workout(USER_ID, WorkoutStatus.ACTIVE, category="run")])
    use_case, ledger, stats, uow = make_finish_workout(repo)

    workout = await use_case.execute(user_id=USER_ID, workout_id=1)

    assert workout.status == WorkoutStatus.FINISHED
    assert workout.finished_at == FINISHED_AT
    assert workout.points == 30
    assert repo.workouts == [workout]
    assert ledger.entries == [
        LedgerEntry(user_id=USER_ID, amount=30, reason="WORKOUT_FINISHED", reference_id=workout.id)
    ]
    assert stats.days == {
        (USER_ID, FINISHED_AT.date()): DailyStats(points=30, kcal=110, active_seconds=600)
    }
    assert uow.committed


async def test_finish_workout_handles_paused_workout() -> None:
    paused = make_workout(USER_ID, WorkoutStatus.PAUSED, category="walk", active_seconds=300)
    use_case, ledger, stats, _ = make_finish_workout(InMemoryWorkoutRepository([paused]))

    workout = await use_case.execute(user_id=USER_ID, workout_id=paused.id)

    assert workout.active_seconds == 300
    assert workout.points == 5
    assert len(ledger.entries) == 1
    assert stats.updates == 1


async def test_finish_workout_returns_finished_workout_without_changes() -> None:
    finished = replace(make_workout(USER_ID, WorkoutStatus.FINISHED), points=7, kcal=20, active_seconds=180)
    repo = InMemoryWorkoutRepository([finished])
    use_case, ledger, stats, uow = make_finish_workout(repo)

    workout = await use_case.execute(user_id=USER_ID, workout_id=finished.id)

    assert workout == finished
    assert repo.workouts == [finished]
    assert ledger.entries == []
    assert stats.updates == 0
    assert not uow.committed


async def test_finish_workout_fails_when_workout_does_not_exist() -> None:
    use_case, ledger, stats, uow = make_finish_workout(InMemoryWorkoutRepository())

    with pytest.raises(WorkoutNotFound):
        await use_case.execute(user_id=USER_ID, workout_id=1)

    assert ledger.entries == []
    assert stats.updates == 0
    assert not uow.committed


async def test_finish_workout_fails_for_other_users_workout() -> None:
    other = make_workout(OTHER_USER_ID, WorkoutStatus.ACTIVE)
    repo = InMemoryWorkoutRepository([other])
    use_case, ledger, stats, uow = make_finish_workout(repo)

    with pytest.raises(WorkoutNotFound):
        await use_case.execute(user_id=USER_ID, workout_id=other.id)

    assert repo.workouts[0].status == WorkoutStatus.ACTIVE
    assert ledger.entries == []
    assert stats.updates == 0
    assert not uow.committed


async def test_finish_workout_with_zero_points_skips_ledger_but_updates_stats() -> None:
    started_just_now = replace(make_workout(USER_ID, WorkoutStatus.ACTIVE), last_resumed_at=FINISHED_AT)
    use_case, ledger, stats, uow = make_finish_workout(InMemoryWorkoutRepository([started_just_now]))

    workout = await use_case.execute(user_id=USER_ID, workout_id=started_just_now.id)

    assert workout.points == 0
    assert ledger.entries == []
    assert stats.updates == 1
    assert uow.committed


async def test_finish_workout_adds_to_existing_daily_stats() -> None:
    first = make_workout(USER_ID, WorkoutStatus.PAUSED, category="run", active_seconds=60)
    second = make_workout(USER_ID, WorkoutStatus.PAUSED, category="run", active_seconds=120, workout_id=2)
    use_case, _, stats, _ = make_finish_workout(InMemoryWorkoutRepository([first, second]))

    await use_case.execute(user_id=USER_ID, workout_id=first.id)
    await use_case.execute(user_id=USER_ID, workout_id=second.id)

    assert stats.days == {
        (USER_ID, FINISHED_AT.date()): DailyStats(points=9, kcal=33, active_seconds=180)
    }


async def test_start_workout_saves_declared_speed() -> None:
    repo = InMemoryWorkoutRepository()

    workout = await StartWorkout(repo, InMemoryPlanLookup(), FakeUnitOfWork()).execute(
        user_id=USER_ID, category="run", speed_kmh=10.5
    )

    assert workout.speed_kmh == 10.5
    assert repo.workouts[0].speed_kmh == 10.5


async def test_start_gym_workout_with_speed_fails_and_adds_nothing() -> None:
    repo = InMemoryWorkoutRepository()
    uow = FakeUnitOfWork()

    with pytest.raises(SpeedNotSupported):
        await StartWorkout(repo, InMemoryPlanLookup(), uow).execute(
            user_id=USER_ID, category="gym", speed_kmh=5
        )

    assert repo.workouts == []
    assert not uow.committed


async def test_finish_workout_just_under_limit_finishes_normally() -> None:
    workout = replace(
        make_workout(USER_ID, WorkoutStatus.PAUSED, category="run", active_seconds=600),
        started_at=FINISHED_AT - MAX_WORKOUT_DURATION + timedelta(seconds=1),
    )
    use_case, ledger, stats, _ = make_finish_workout(InMemoryWorkoutRepository([workout]))

    result = await use_case.execute(user_id=USER_ID, workout_id=workout.id)

    assert result.status == WorkoutStatus.FINISHED
    assert result.points == 30
    assert len(ledger.entries) == 1
    assert stats.updates == 1


@pytest.mark.parametrize("status", [WorkoutStatus.ACTIVE, WorkoutStatus.PAUSED])
@pytest.mark.parametrize("over_limit", [timedelta(0), timedelta(hours=1)], ids=["exactly-12h", "past-limit"])
async def test_finish_workout_past_limit_cancels_without_points_or_stats(
    status: WorkoutStatus, over_limit: timedelta
) -> None:
    workout = replace(
        make_workout(USER_ID, status, active_seconds=600),
        started_at=FINISHED_AT - MAX_WORKOUT_DURATION - over_limit,
    )
    repo = InMemoryWorkoutRepository([workout])
    use_case, ledger, stats, uow = make_finish_workout(repo)

    result = await use_case.execute(user_id=USER_ID, workout_id=workout.id)

    assert result.status == WorkoutStatus.CANCELLED
    assert result.points == 0
    assert result.kcal == 0
    assert result.finished_at is None
    assert repo.workouts == [result]
    assert ledger.entries == []
    assert stats.updates == 0
    assert uow.committed


async def test_finish_workout_returns_cancelled_workout_without_changes() -> None:
    cancelled = make_workout(USER_ID, WorkoutStatus.CANCELLED)
    repo = InMemoryWorkoutRepository([cancelled])
    use_case, ledger, stats, uow = make_finish_workout(repo)

    result = await use_case.execute(user_id=USER_ID, workout_id=cancelled.id)

    assert result == cancelled
    assert repo.workouts == [cancelled]
    assert ledger.entries == []
    assert stats.updates == 0
    assert not uow.committed


async def test_cancel_expired_workouts_cancels_only_expired_ongoing_workouts() -> None:
    limit = FINISHED_AT - MAX_WORKOUT_DURATION
    expired_active = replace(make_workout(1, WorkoutStatus.ACTIVE, workout_id=1), started_at=limit)
    expired_paused = replace(make_workout(2, WorkoutStatus.PAUSED, workout_id=2), started_at=limit)
    fresh = replace(
        make_workout(3, WorkoutStatus.ACTIVE, workout_id=3), started_at=limit + timedelta(seconds=1)
    )
    old_finished = replace(make_workout(4, WorkoutStatus.FINISHED, workout_id=4), started_at=limit)
    repo = InMemoryWorkoutRepository([expired_active, expired_paused, fresh, old_finished])
    uow = FakeUnitOfWork()

    cancelled = await CancelExpiredWorkouts(repo, uow, clock=lambda: FINISHED_AT).execute()

    assert cancelled == 2
    assert [workout.status for workout in repo.workouts] == [
        WorkoutStatus.CANCELLED,
        WorkoutStatus.CANCELLED,
        WorkoutStatus.ACTIVE,
        WorkoutStatus.FINISHED,
    ]
    assert repo.workouts[2:] == [fresh, old_finished]
    assert uow.committed
