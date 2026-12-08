from dataclasses import dataclass, replace
from datetime import UTC, date, datetime

from app.plans.plan import Plan, PlanExercise
from app.workouts.domain.sets import WorkoutSet
from app.workouts.domain.values import WorkoutCategory, WorkoutStatus
from app.workouts.domain.workout import Workout
from app.workouts.ports import DayStats


class InMemoryWorkoutRepository:
    def __init__(self, workouts: list[Workout] | None = None) -> None:
        self.workouts = list(workouts or [])

    async def get_ongoing_for_user(self, user_id: int) -> Workout | None:
        for workout in self.workouts:
            if workout.user_id == user_id and workout.status in (WorkoutStatus.ACTIVE, WorkoutStatus.PAUSED):
                return workout
        return None

    async def get_for_user(self, workout_id: int, user_id: int) -> Workout | None:
        for workout in self.workouts:
            if workout.id == workout_id and workout.user_id == user_id:
                return workout
        return None

    async def get_for_user_for_update(self, workout_id: int, user_id: int) -> Workout | None:
        workout = await self.get_for_user(workout_id, user_id)
        return replace(workout) if workout is not None else None

    async def list_expired_for_update(self, started_until: datetime) -> list[Workout]:
        return [
            replace(workout)
            for workout in self.workouts
            if workout.status in (WorkoutStatus.ACTIVE, WorkoutStatus.PAUSED)
            and workout.started_at <= started_until
        ]

    async def list_for_user(self, user_id: int) -> list[Workout]:
        own = [workout for workout in self.workouts if workout.user_id == user_id]
        return sorted(own, key=lambda workout: workout.started_at, reverse=True)

    async def list_finished_for_user_between(
        self, user_id: int, finished_from: datetime, finished_to: datetime
    ) -> list[Workout]:
        matching = [
            workout
            for workout in self.workouts
            if workout.user_id == user_id
            and workout.status == WorkoutStatus.FINISHED
            and workout.finished_at is not None
            and finished_from <= workout.finished_at < finished_to
        ]
        return sorted(matching, key=lambda workout: workout.finished_at or finished_from, reverse=True)

    async def get_previous_finished_with_plan(
        self, user_id: int, plan_id: int, finished_before: datetime
    ) -> Workout | None:
        finished = [
            (workout.finished_at, workout)
            for workout in self.workouts
            if workout.user_id == user_id
            and workout.plan_id == plan_id
            and workout.status == WorkoutStatus.FINISHED
            and workout.finished_at is not None
            and workout.finished_at < finished_before
        ]
        return max(finished, key=lambda item: item[0])[1] if finished else None

    async def add(
        self,
        user_id: int,
        category: WorkoutCategory,
        started_at: datetime,
        speed_kmh: float | None,
        plan_id: int | None,
    ) -> Workout:
        workout = Workout(
            id=len(self.workouts) + 1,
            user_id=user_id,
            category=category,
            status=WorkoutStatus.ACTIVE,
            started_at=started_at,
            last_resumed_at=started_at,
            active_seconds=0,
            points=0,
            kcal=0,
            finished_at=None,
            speed_kmh=speed_kmh,
            plan_id=plan_id,
        )
        self.workouts.append(workout)
        return workout

    async def save(self, workout: Workout) -> None:
        self.workouts = [replace(workout) if w.id == workout.id else w for w in self.workouts]


class InMemoryWorkoutSetRepository:
    def __init__(self, sets: list[WorkoutSet] | None = None) -> None:
        self.sets = list(sets or [])

    async def list_for_workout(self, workout_id: int) -> list[WorkoutSet]:
        return [logged for logged in self.sets if logged.workout_id == workout_id]

    async def add(self, workout_set: WorkoutSet) -> None:
        self.sets.append(workout_set)


class InMemoryPlanRepository:
    def __init__(self) -> None:
        self.plans: dict[int, Plan] = {}
        self._last_id = 0

    async def add(self, user_id: int, name: str, exercises: list[PlanExercise]) -> Plan:
        self._last_id += 1
        plan = Plan(
            id=self._last_id,
            user_id=user_id,
            name=name,
            exercises=exercises,
            created_at=datetime.now(UTC),
        )
        self.plans[plan.id] = plan
        return plan

    async def list_for_user(self, user_id: int) -> list[Plan]:
        own = [plan for plan in self.plans.values() if plan.user_id == user_id]
        return sorted(own, key=lambda plan: plan.id, reverse=True)

    async def get_for_user(self, plan_id: int, user_id: int) -> Plan | None:
        plan = self.plans.get(plan_id)
        return plan if plan is not None and plan.user_id == user_id else None

    async def delete_for_user(self, plan_id: int, user_id: int) -> bool:
        if await self.get_for_user(plan_id, user_id) is None:
            return False
        del self.plans[plan_id]
        return True


class InMemoryPlanLookup:
    def __init__(self, owners: dict[int, int] | None = None) -> None:
        self.owners = dict(owners or {})

    async def exists_for_user(self, plan_id: int, user_id: int) -> bool:
        return self.owners.get(plan_id) == user_id


@dataclass(frozen=True)
class LedgerEntry:
    user_id: int
    amount: int
    reason: str
    reference_id: int | None


class InMemoryPointsLedger:
    def __init__(self) -> None:
        self.entries: list[LedgerEntry] = []

    async def append(self, user_id: int, amount: int, reason: str, reference_id: int | None) -> None:
        self.entries.append(LedgerEntry(user_id, amount, reason, reference_id))


@dataclass(frozen=True)
class DailyStats:
    points: int = 0
    kcal: int = 0
    active_seconds: int = 0


class InMemoryStatsReadModel:
    def __init__(self) -> None:
        self.days: dict[tuple[int, date], DailyStats] = {}
        self.updates = 0

    async def add_to_day(
        self, user_id: int, day: date, points: int, kcal: int, active_seconds: int
    ) -> None:
        current = self.days.get((user_id, day), DailyStats())
        self.days[(user_id, day)] = DailyStats(
            points=current.points + points,
            kcal=current.kcal + kcal,
            active_seconds=current.active_seconds + active_seconds,
        )
        self.updates += 1

    async def list_days_for_user(self, user_id: int) -> list[DayStats]:
        own = [
            DayStats(day=day, points=s.points, kcal=s.kcal, active_seconds=s.active_seconds)
            for (owner, day), s in self.days.items()
            if owner == user_id
        ]
        return sorted(own, key=lambda stats: stats.day, reverse=True)


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.committed = False

    async def commit(self) -> None:
        self.committed = True


class InMemoryUserRepository:
    def __init__(self, emails: list[str] | None = None) -> None:
        self.users: dict[str, str] = {email: "existing-hash" for email in emails or []}

    async def email_exists(self, email: str) -> bool:
        return email in self.users

    async def add(self, email: str, password_hash: str) -> int:
        self.users[email] = password_hash
        return len(self.users)


def fake_hash_password(password: str) -> str:
    return f"hashed:{password}"
