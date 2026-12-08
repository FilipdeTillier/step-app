"""workout speed

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-16
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("workouts", sa.Column("speed_kmh", sa.Double(), nullable=True))
    op.create_check_constraint(
        "ck_workouts_speed_kmh_range",
        "workouts",
        "speed_kmh IS NULL OR (speed_kmh > 0 AND speed_kmh <= 80)",
    )
    op.create_check_constraint(
        "ck_workouts_gym_no_speed",
        "workouts",
        "category <> 'gym' OR speed_kmh IS NULL",
    )


def downgrade() -> None:
    op.drop_constraint("ck_workouts_gym_no_speed", "workouts", type_="check")
    op.drop_constraint("ck_workouts_speed_kmh_range", "workouts", type_="check")
    op.drop_column("workouts", "speed_kmh")
