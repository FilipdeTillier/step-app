from datetime import date

from app.workouts.domain.errors import WorkoutNotFound
from app.workouts.domain.rules import stats_day_bounds
from app.workouts.domain.sets import ExerciseSummary, WorkoutSet, summarize_sets
from app.workouts.domain.workout import Workout
from app.workouts.ports import DayStats, StatsReadModel, WorkoutRepository, WorkoutSetRepository


class GetWorkout:
    def __init__(self, workouts: WorkoutRepository) -> None:
        self._workouts = workouts

    async def execute(self, user_id: int, workout_id: int) -> Workout:
        workout = await self._workouts.get_for_user(workout_id, user_id)
        if workout is None:
            raise WorkoutNotFound(workout_id)
        return workout


class ListWorkouts:
    def __init__(self, workouts: WorkoutRepository) -> None:
        self._workouts = workouts

    async def execute(self, user_id: int, day: date | None = None) -> list[Workout]:
        if day is None:
            return await self._workouts.list_for_user(user_id)
        finished_from, finished_to = stats_day_bounds(day)
        return await self._workouts.list_finished_for_user_between(user_id, finished_from, finished_to)


class GetCurrentWorkout:
    def __init__(self, workouts: WorkoutRepository) -> None:
        self._workouts = workouts

    async def execute(self, user_id: int) -> Workout | None:
        return await self._workouts.get_ongoing_for_user(user_id)


class ListWorkoutSets:
    def __init__(self, workouts: WorkoutRepository, sets: WorkoutSetRepository) -> None:
        self._workouts = workouts
        self._sets = sets

    async def execute(self, user_id: int, workout_id: int) -> list[WorkoutSet]:
        if await self._workouts.get_for_user(workout_id, user_id) is None:
            raise WorkoutNotFound(workout_id)
        return await self._sets.list_for_workout(workout_id)


class GetWorkoutSummary:
    def __init__(self, workouts: WorkoutRepository, sets: WorkoutSetRepository) -> None:
        self._workouts = workouts
        self._sets = sets

    async def execute(self, user_id: int, workout_id: int) -> list[ExerciseSummary]:
        workout = await self._workouts.get_for_user(workout_id, user_id)
        if workout is None:
            raise WorkoutNotFound(workout_id)
        current = await self._sets.list_for_workout(workout.id)
        return summarize_sets(current, await self._previous_sets(workout))

    async def _previous_sets(self, workout: Workout) -> list[WorkoutSet]:
        if workout.plan_id is None:
            return []
        previous = await self._workouts.get_previous_finished_with_plan(
            workout.user_id, workout.plan_id, finished_before=workout.started_at
        )
        return await self._sets.list_for_workout(previous.id) if previous is not None else []


class ListDailyStats:
    def __init__(self, stats: StatsReadModel) -> None:
        self._stats = stats

    async def execute(self, user_id: int) -> list[DayStats]:
        return await self._stats.list_days_for_user(user_id)
