from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.shared.auth import CurrentUserId
from app.workouts.commands import FinishWorkout, LogSet, StartWorkout
from app.workouts.dependencies import (
    get_finish_workout,
    get_get_current_workout,
    get_get_workout,
    get_get_workout_summary,
    get_list_daily_stats,
    get_list_workout_sets,
    get_list_workouts,
    get_log_set,
    get_start_workout,
)
from app.workouts.domain.errors import (
    PlanNotFound,
    PlanNotSupported,
    SetsNotSupported,
    SpeedNotSupported,
    WorkoutAlreadyInProgress,
    WorkoutNotFound,
    WorkoutNotInProgress,
)
from app.workouts.queries import (
    GetCurrentWorkout,
    GetWorkout,
    GetWorkoutSummary,
    ListDailyStats,
    ListWorkouts,
    ListWorkoutSets,
)
from app.workouts.schemas import (
    DayStatsResponse,
    ExerciseSummaryResponse,
    LogSetRequest,
    StartWorkoutRequest,
    WorkoutResponse,
    WorkoutSetResponse,
)

router = APIRouter(prefix="/workouts", tags=["workouts"])
stats_router = APIRouter(prefix="/stats", tags=["stats"])


@router.post("/start", status_code=status.HTTP_201_CREATED)
async def start_workout(
    body: StartWorkoutRequest,
    user_id: CurrentUserId,
    use_case: Annotated[StartWorkout, Depends(get_start_workout)],
) -> WorkoutResponse:
    try:
        workout = await use_case.execute(
            user_id=user_id, category=body.category, speed_kmh=body.speed_kmh, plan_id=body.plan_id
        )
    except SpeedNotSupported:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Speed is not supported for category {body.category}.",
        ) from None
    except PlanNotSupported:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Plan is not supported for category {body.category}.",
        ) from None
    except PlanNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found.") from None
    except WorkoutAlreadyInProgress:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You already have a workout in progress.",
        ) from None
    return WorkoutResponse.from_domain(workout)


@router.get("")
async def list_workouts(
    user_id: CurrentUserId,
    query: Annotated[ListWorkouts, Depends(get_list_workouts)],
    day: date | None = None,
) -> list[WorkoutResponse]:
    workouts = await query.execute(user_id=user_id, day=day)
    return [WorkoutResponse.from_domain(workout) for workout in workouts]


@router.get("/current")
async def get_current_workout(
    user_id: CurrentUserId,
    query: Annotated[GetCurrentWorkout, Depends(get_get_current_workout)],
) -> WorkoutResponse | None:
    workout = await query.execute(user_id=user_id)
    return WorkoutResponse.from_domain(workout) if workout is not None else None


@router.get("/{workout_id}")
async def get_workout(
    workout_id: int,
    user_id: CurrentUserId,
    query: Annotated[GetWorkout, Depends(get_get_workout)],
) -> WorkoutResponse:
    try:
        workout = await query.execute(user_id=user_id, workout_id=workout_id)
    except WorkoutNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workout not found.") from None
    return WorkoutResponse.from_domain(workout)


@router.post("/{workout_id}/stop", status_code=status.HTTP_200_OK)
async def stop_workout(
    workout_id: int,
    user_id: CurrentUserId,
    use_case: Annotated[FinishWorkout, Depends(get_finish_workout)],
) -> WorkoutResponse:
    try:
        workout = await use_case.execute(user_id=user_id, workout_id=workout_id)
    except WorkoutNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workout not found.") from None
    return WorkoutResponse.from_domain(workout)


@router.post("/{workout_id}/sets", status_code=status.HTTP_201_CREATED)
async def log_set(
    workout_id: int,
    body: LogSetRequest,
    user_id: CurrentUserId,
    use_case: Annotated[LogSet, Depends(get_log_set)],
) -> WorkoutSetResponse:
    try:
        workout_set = await use_case.execute(
            user_id=user_id,
            workout_id=workout_id,
            exercise=body.exercise,
            reps=body.reps,
            weight_kg=body.weight_kg,
        )
    except WorkoutNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workout not found.") from None
    except SetsNotSupported:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Sets can only be logged in a gym workout."
        ) from None
    except WorkoutNotInProgress:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Workout is not in progress."
        ) from None
    return WorkoutSetResponse.from_domain(workout_set)


@router.get("/{workout_id}/sets")
async def list_workout_sets(
    workout_id: int,
    user_id: CurrentUserId,
    query: Annotated[ListWorkoutSets, Depends(get_list_workout_sets)],
) -> list[WorkoutSetResponse]:
    try:
        sets = await query.execute(user_id=user_id, workout_id=workout_id)
    except WorkoutNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workout not found.") from None
    return [WorkoutSetResponse.from_domain(workout_set) for workout_set in sets]


@router.get("/{workout_id}/summary")
async def get_workout_summary(
    workout_id: int,
    user_id: CurrentUserId,
    query: Annotated[GetWorkoutSummary, Depends(get_get_workout_summary)],
) -> list[ExerciseSummaryResponse]:
    try:
        summaries = await query.execute(user_id=user_id, workout_id=workout_id)
    except WorkoutNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workout not found.") from None
    return [ExerciseSummaryResponse.from_domain(summary) for summary in summaries]


@stats_router.get("/daily")
async def list_daily_stats(
    user_id: CurrentUserId,
    query: Annotated[ListDailyStats, Depends(get_list_daily_stats)],
) -> list[DayStatsResponse]:
    days = await query.execute(user_id=user_id)
    return [DayStatsResponse.from_read_model(stats) for stats in days]
