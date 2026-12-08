"""workout cancelled status

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-27
"""
from collections.abc import Sequence

from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint("ck_workouts_status", "workouts", type_="check")
    op.create_check_constraint(
        "ck_workouts_status",
        "workouts",
        "status IN ('ACTIVE', 'PAUSED', 'FINISHED', 'CANCELLED')",
    )


def downgrade() -> None:
    op.execute(
        "UPDATE workouts SET status = 'FINISHED', finished_at = updated_at WHERE status = 'CANCELLED'"
    )
    op.drop_constraint("ck_workouts_status", "workouts", type_="check")
    op.create_check_constraint(
        "ck_workouts_status",
        "workouts",
        "status IN ('ACTIVE', 'PAUSED', 'FINISHED')",
    )
