from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.shared.db import Base


class PlanExerciseRow(Base):
    __tablename__ = "plan_exercises"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    plan_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("workout_plans.id", ondelete="CASCADE", name="fk_plan_exercises_plan_id"),
        nullable=False,
    )
    exercise: Mapped[str] = mapped_column(Text, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    target_sets: Mapped[int] = mapped_column(Integer, nullable=False)
    target_reps: Mapped[int] = mapped_column(Integer, nullable=False)
    target_weight_kg: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)

    __table_args__ = (
        UniqueConstraint("plan_id", "position", name="uq_plan_exercises_plan_position"),
        CheckConstraint(
            "exercise IN ('squat', 'bench_press', 'deadlift', 'overhead_press', 'barbell_row', "
            "'pull_up', 'dip', 'lunge', 'leg_press', 'biceps_curl')",
            name="ck_plan_exercises_exercise",
        ),
        CheckConstraint("position > 0", name="ck_plan_exercises_position_positive"),
        CheckConstraint("target_sets > 0", name="ck_plan_exercises_target_sets_positive"),
        CheckConstraint("target_reps > 0", name="ck_plan_exercises_target_reps_positive"),
        CheckConstraint("target_weight_kg >= 0", name="ck_plan_exercises_target_weight_non_negative"),
    )


class WorkoutPlanRow(Base):
    __tablename__ = "workout_plans"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    exercises: Mapped[list[PlanExerciseRow]] = relationship(
        lazy="selectin", order_by=PlanExerciseRow.position
    )

    __table_args__ = (
        CheckConstraint("char_length(name) BETWEEN 1 AND 50", name="ck_workout_plans_name_length"),
        Index("ix_workout_plans_user_id", "user_id"),
    )
