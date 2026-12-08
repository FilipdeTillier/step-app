from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.db import get_session
from app.workouts.commands import FinishWorkout, LogSet, StartWorkout
from app.workouts.postgres.repositories import (
    PostgresPlanLookup,
    PostgresPointsLedger,
    PostgresStatsReadModel,
    PostgresWorkoutRepository,
    PostgresWorkoutSetRepository,
)
from app.workouts.postgres.unit_of_work import PostgresUnitOfWork
from app.workouts.queries import (
    GetCurrentWorkout,
    GetWorkout,
    GetWorkoutSummary,
    ListDailyStats,
    ListWorkouts,
    ListWorkoutSets,
)


def utc_now() -> datetime:
    return datetime.now(UTC)


def get_start_workout(session: Annotated[AsyncSession, Depends(get_session)]) -> StartWorkout:
    return StartWorkout(
        workouts=PostgresWorkoutRepository(session),
        plans=PostgresPlanLookup(session),
        uow=PostgresUnitOfWork(session),
    )


def get_log_set(session: Annotated[AsyncSession, Depends(get_session)]) -> LogSet:
    return LogSet(
        workouts=PostgresWorkoutRepository(session),
        sets=PostgresWorkoutSetRepository(session),
        uow=PostgresUnitOfWork(session),
    )


def get_finish_workout(session: Annotated[AsyncSession, Depends(get_session)]) -> FinishWorkout:
    return FinishWorkout(
        workouts=PostgresWorkoutRepository(session),
        ledger=PostgresPointsLedger(session),
        stats=PostgresStatsReadModel(session),
        uow=PostgresUnitOfWork(session),
        clock=utc_now,
    )


def get_get_workout(session: Annotated[AsyncSession, Depends(get_session)]) -> GetWorkout:
    return GetWorkout(PostgresWorkoutRepository(session))


def get_get_workout_summary(session: Annotated[AsyncSession, Depends(get_session)]) -> GetWorkoutSummary:
    return GetWorkoutSummary(PostgresWorkoutRepository(session), PostgresWorkoutSetRepository(session))


def get_list_workout_sets(session: Annotated[AsyncSession, Depends(get_session)]) -> ListWorkoutSets:
    return ListWorkoutSets(PostgresWorkoutRepository(session), PostgresWorkoutSetRepository(session))


def get_list_workouts(session: Annotated[AsyncSession, Depends(get_session)]) -> ListWorkouts:
    return ListWorkouts(PostgresWorkoutRepository(session))


def get_get_current_workout(session: Annotated[AsyncSession, Depends(get_session)]) -> GetCurrentWorkout:
    return GetCurrentWorkout(PostgresWorkoutRepository(session))


def get_list_daily_stats(session: Annotated[AsyncSession, Depends(get_session)]) -> ListDailyStats:
    return ListDailyStats(PostgresStatsReadModel(session))
