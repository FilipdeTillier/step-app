from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.plans.plan import Plan, PlanExercise
from app.shared.exercises import Exercise

PlanName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]


class PlanExerciseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    exercise: Exercise
    target_sets: int = Field(gt=0, le=100)
    target_reps: int = Field(gt=0, le=1000)
    target_weight_kg: Decimal | None = Field(default=None, ge=0, max_digits=6, decimal_places=2)

    def to_plan_exercise(self) -> PlanExercise:
        return PlanExercise(
            exercise=self.exercise,
            target_sets=self.target_sets,
            target_reps=self.target_reps,
            target_weight_kg=self.target_weight_kg,
        )


class CreatePlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PlanName
    exercises: list[PlanExerciseRequest] = Field(min_length=1, max_length=20)


class PlanExerciseResponse(BaseModel):
    position: int
    exercise: Exercise
    target_sets: int
    target_reps: int
    target_weight_kg: float | None


class PlanResponse(BaseModel):
    id: int
    name: str
    exercises: list[PlanExerciseResponse]
    created_at: datetime

    @classmethod
    def from_plan(cls, plan: Plan) -> "PlanResponse":
        return cls(
            id=plan.id,
            name=plan.name,
            exercises=[
                PlanExerciseResponse(
                    position=position,
                    exercise=item.exercise,
                    target_sets=item.target_sets,
                    target_reps=item.target_reps,
                    target_weight_kg=(
                        float(item.target_weight_kg) if item.target_weight_kg is not None else None
                    ),
                )
                for position, item in enumerate(plan.exercises, start=1)
            ],
            created_at=plan.created_at,
        )
