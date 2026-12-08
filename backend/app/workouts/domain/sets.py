from dataclasses import dataclass
from decimal import Decimal

from app.shared.exercises import Exercise


@dataclass(frozen=True)
class WorkoutSet:
    workout_id: int
    exercise: Exercise
    set_number: int
    reps: int
    weight_kg: Decimal


@dataclass(frozen=True)
class ExerciseTotals:
    sets: int
    total_reps: int
    volume_kg: Decimal
    max_weight_kg: Decimal


@dataclass(frozen=True)
class ExerciseSummary:
    exercise: Exercise
    current: ExerciseTotals
    previous: ExerciseTotals | None


def next_set_number(logged_sets: list[WorkoutSet], exercise: Exercise) -> int:
    numbers = [logged.set_number for logged in logged_sets if logged.exercise == exercise]
    return max(numbers, default=0) + 1


def summarize_sets(current: list[WorkoutSet], previous: list[WorkoutSet]) -> list[ExerciseSummary]:
    previous_totals = _totals_by_exercise(previous)
    return [
        ExerciseSummary(exercise=exercise, current=totals, previous=previous_totals.get(exercise))
        for exercise, totals in _totals_by_exercise(current).items()
    ]


def _totals_by_exercise(sets: list[WorkoutSet]) -> dict[Exercise, ExerciseTotals]:
    grouped: dict[Exercise, list[WorkoutSet]] = {}
    for logged in sets:
        grouped.setdefault(logged.exercise, []).append(logged)
    return {
        exercise: ExerciseTotals(
            sets=len(group),
            total_reps=sum(logged.reps for logged in group),
            volume_kg=sum((logged.reps * logged.weight_kg for logged in group), Decimal(0)),
            max_weight_kg=max(logged.weight_kg for logged in group),
        )
        for exercise, group in grouped.items()
    }
