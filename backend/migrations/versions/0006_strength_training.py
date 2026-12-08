"""strength training

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-27
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

EXERCISE_IN_CATALOG = (
    "exercise IN ('squat', 'bench_press', 'deadlift', 'overhead_press', 'barbell_row', "
    "'pull_up', 'dip', 'lunge', 'leg_press', 'biceps_curl')"
)


def upgrade() -> None:
    op.create_table(
        "workout_plans",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("char_length(name) BETWEEN 1 AND 50", name="ck_workout_plans_name_length"),
    )
    op.create_index("ix_workout_plans_user_id", "workout_plans", ["user_id"])
    op.create_table(
        "plan_exercises",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("plan_id", sa.BigInteger(), nullable=False),
        sa.Column("exercise", sa.Text(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("target_sets", sa.Integer(), nullable=False),
        sa.Column("target_reps", sa.Integer(), nullable=False),
        sa.Column("target_weight_kg", sa.Numeric(6, 2), nullable=True),
        sa.ForeignKeyConstraint(
            ["plan_id"], ["workout_plans.id"], name="fk_plan_exercises_plan_id", ondelete="CASCADE"
        ),
        sa.UniqueConstraint("plan_id", "position", name="uq_plan_exercises_plan_position"),
        sa.CheckConstraint(EXERCISE_IN_CATALOG, name="ck_plan_exercises_exercise"),
        sa.CheckConstraint("position > 0", name="ck_plan_exercises_position_positive"),
        sa.CheckConstraint("target_sets > 0", name="ck_plan_exercises_target_sets_positive"),
        sa.CheckConstraint("target_reps > 0", name="ck_plan_exercises_target_reps_positive"),
        sa.CheckConstraint("target_weight_kg >= 0", name="ck_plan_exercises_target_weight_non_negative"),
    )
    op.create_table(
        "workout_sets",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("workout_id", sa.BigInteger(), nullable=False),
        sa.Column("exercise", sa.Text(), nullable=False),
        sa.Column("set_number", sa.Integer(), nullable=False),
        sa.Column("reps", sa.Integer(), nullable=False),
        sa.Column("weight_kg", sa.Numeric(6, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["workout_id"], ["workouts.id"], name="fk_workout_sets_workout_id"),
        sa.UniqueConstraint(
            "workout_id", "exercise", "set_number", name="uq_workout_sets_workout_exercise_number"
        ),
        sa.CheckConstraint(EXERCISE_IN_CATALOG, name="ck_workout_sets_exercise"),
        sa.CheckConstraint("set_number > 0", name="ck_workout_sets_set_number_positive"),
        sa.CheckConstraint("reps > 0", name="ck_workout_sets_reps_positive"),
        sa.CheckConstraint("weight_kg >= 0", name="ck_workout_sets_weight_non_negative"),
    )
    op.add_column("workouts", sa.Column("plan_id", sa.BigInteger(), nullable=True))
    op.create_foreign_key(
        "fk_workouts_plan_id", "workouts", "workout_plans", ["plan_id"], ["id"], ondelete="SET NULL"
    )
    op.create_check_constraint(
        "ck_workouts_plan_only_gym", "workouts", "category = 'gym' OR plan_id IS NULL"
    )
    op.create_index("ix_workouts_plan_id", "workouts", ["plan_id"])


def downgrade() -> None:
    op.drop_index("ix_workouts_plan_id", table_name="workouts")
    op.drop_constraint("ck_workouts_plan_only_gym", "workouts", type_="check")
    op.drop_constraint("fk_workouts_plan_id", "workouts", type_="foreignkey")
    op.drop_column("workouts", "plan_id")
    op.drop_table("workout_sets")
    op.drop_table("plan_exercises")
    op.drop_index("ix_workout_plans_user_id", table_name="workout_plans")
    op.drop_table("workout_plans")
