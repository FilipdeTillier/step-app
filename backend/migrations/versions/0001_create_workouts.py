"""create workouts

Revision ID: 0001
Revises:
Create Date: 2026-12-08
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "workouts",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        # TODO: FK -> users.id, gdy powstanie tabela users.
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("category", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'ACTIVE'")),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_resumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("active_seconds", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("points", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("kcal", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("category IN ('walk', 'run', 'bike', 'gym')", name="ck_workouts_category"),
        sa.CheckConstraint("status IN ('ACTIVE', 'PAUSED', 'FINISHED')", name="ck_workouts_status"),
        sa.CheckConstraint("active_seconds >= 0", name="ck_workouts_active_seconds_non_negative"),
        sa.CheckConstraint("points >= 0", name="ck_workouts_points_non_negative"),
        sa.CheckConstraint("kcal >= 0", name="ck_workouts_kcal_non_negative"),
        sa.CheckConstraint("(status = 'FINISHED') = (finished_at IS NOT NULL)", name="finished_consistency"),
        sa.CheckConstraint("(status = 'ACTIVE') = (last_resumed_at IS NOT NULL)", name="resumed_consistency"),
    )
    op.create_index(
        "one_active_workout_per_user",
        "workouts",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('ACTIVE', 'PAUSED')"),
    )
    op.create_index(
        "ix_workouts_user_started",
        "workouts",
        ["user_id", sa.text("started_at DESC")],
    )


def downgrade() -> None:
    op.drop_index("ix_workouts_user_started", table_name="workouts")
    op.drop_index("one_active_workout_per_user", table_name="workouts")
    op.drop_table("workouts")
