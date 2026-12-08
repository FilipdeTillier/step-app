from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.shared.exercises import Exercise


@dataclass(frozen=True)
class PlanExercise:
    exercise: Exercise
    target_sets: int
    target_reps: int
    target_weight_kg: Decimal | None


@dataclass(frozen=True)
class Plan:
    id: int
    user_id: int
    name: str
    exercises: list[PlanExercise]
    created_at: datetime
