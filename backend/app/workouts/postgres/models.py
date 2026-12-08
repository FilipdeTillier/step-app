from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    Double,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.db import Base


class Workout(Base):
    """Pojedynczy trening użytkownika, od startu do zakończenia. Źródło prawdy (write model)."""

    __tablename__ = "workouts"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    # TODO: ForeignKey("users.id"), gdy powstanie tabela users.
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    category: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'ACTIVE'"))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_resumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    active_seconds: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    points: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    kcal: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    speed_kmh: Mapped[float | None] = mapped_column(Double, nullable=True)
    plan_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("workout_plans.id", ondelete="SET NULL", name="fk_workouts_plan_id"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        CheckConstraint("category IN ('walk', 'run', 'bike', 'gym')", name="ck_workouts_category"),
        CheckConstraint("status IN ('ACTIVE', 'PAUSED', 'FINISHED', 'CANCELLED')", name="ck_workouts_status"),
        CheckConstraint("active_seconds >= 0", name="ck_workouts_active_seconds_non_negative"),
        CheckConstraint("points >= 0", name="ck_workouts_points_non_negative"),
        CheckConstraint("kcal >= 0", name="ck_workouts_kcal_non_negative"),
        CheckConstraint("(status = 'FINISHED') = (finished_at IS NOT NULL)", name="finished_consistency"),
        CheckConstraint("(status = 'ACTIVE') = (last_resumed_at IS NOT NULL)", name="resumed_consistency"),
        CheckConstraint(
            "speed_kmh IS NULL OR (speed_kmh > 0 AND speed_kmh <= 80)", name="ck_workouts_speed_kmh_range"
        ),
        CheckConstraint("category <> 'gym' OR speed_kmh IS NULL", name="ck_workouts_gym_no_speed"),
        CheckConstraint("category = 'gym' OR plan_id IS NULL", name="ck_workouts_plan_only_gym"),
        Index(
            "one_active_workout_per_user",
            "user_id",
            unique=True,
            postgresql_where=text("status IN ('ACTIVE', 'PAUSED')"),
        ),
        Index("ix_workouts_user_started", "user_id", started_at.desc()),
        Index("ix_workouts_plan_id", "plan_id"),
    )


class WorkoutSetRow(Base):
    __tablename__ = "workout_sets"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    workout_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("workouts.id", name="fk_workout_sets_workout_id"), nullable=False
    )
    exercise: Mapped[str] = mapped_column(Text, nullable=False)
    set_number: Mapped[int] = mapped_column(Integer, nullable=False)
    reps: Mapped[int] = mapped_column(Integer, nullable=False)
    weight_kg: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint(
            "workout_id", "exercise", "set_number", name="uq_workout_sets_workout_exercise_number"
        ),
        CheckConstraint(
            "exercise IN ('squat', 'bench_press', 'deadlift', 'overhead_press', 'barbell_row', "
            "'pull_up', 'dip', 'lunge', 'leg_press', 'biceps_curl')",
            name="ck_workout_sets_exercise",
        ),
        CheckConstraint("set_number > 0", name="ck_workout_sets_set_number_positive"),
        CheckConstraint("reps > 0", name="ck_workout_sets_reps_positive"),
        CheckConstraint("weight_kg >= 0", name="ck_workout_sets_weight_non_negative"),
    )


class PointsLedgerEntry(Base):
    __tablename__ = "points_ledger"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    reference_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (Index("ix_points_ledger_user_id", "user_id"),)


class UserDailyStats(Base):
    __tablename__ = "user_daily_stats"

    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    points: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    kcal: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    active_seconds: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))

    __table_args__ = (
        CheckConstraint("points >= 0", name="ck_user_daily_stats_points_non_negative"),
        CheckConstraint("kcal >= 0", name="ck_user_daily_stats_kcal_non_negative"),
        CheckConstraint("active_seconds >= 0", name="ck_user_daily_stats_active_seconds_non_negative"),
    )
