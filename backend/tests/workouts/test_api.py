from collections.abc import Iterator
from dataclasses import replace
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.shared.auth import STUB_USER_ID
from app.workouts.commands import FinishWorkout, LogSet, StartWorkout
from app.workouts.dependencies import (
    get_finish_workout,
    get_get_current_workout,
    get_get_workout,
    get_get_workout_summary,
    get_list_daily_stats,
    get_list_workout_sets,
    get_list_workouts,
    get_log_set,
    get_start_workout,
)
from app.workouts.domain.values import WorkoutStatus
from app.workouts.domain.workout import Workout
from app.workouts.queries import (
    GetCurrentWorkout,
    GetWorkout,
    GetWorkoutSummary,
    ListDailyStats,
    ListWorkouts,
    ListWorkoutSets,
)
from tests.fakes import (
    DailyStats,
    FakeUnitOfWork,
    InMemoryPlanLookup,
    InMemoryPointsLedger,
    InMemoryStatsReadModel,
    InMemoryWorkoutRepository,
    InMemoryWorkoutSetRepository,
)
from tests.workouts.factories import NOW, make_workout

FINISHED_AT = NOW + timedelta(minutes=10)
OWN_PLAN_ID = 1
FOREIGN_PLAN_ID = 2


@pytest.fixture
def repository() -> Iterator[InMemoryWorkoutRepository]:
    repo = InMemoryWorkoutRepository()
    sets = InMemoryWorkoutSetRepository()
    plans = InMemoryPlanLookup({OWN_PLAN_ID: STUB_USER_ID, FOREIGN_PLAN_ID: STUB_USER_ID + 1})
    app.dependency_overrides[get_start_workout] = lambda: StartWorkout(repo, plans, FakeUnitOfWork())
    app.dependency_overrides[get_log_set] = lambda: LogSet(repo, sets, FakeUnitOfWork())
    app.dependency_overrides[get_list_workout_sets] = lambda: ListWorkoutSets(repo, sets)
    app.dependency_overrides[get_get_workout_summary] = lambda: GetWorkoutSummary(repo, sets)
    app.dependency_overrides[get_finish_workout] = lambda: FinishWorkout(
        repo, InMemoryPointsLedger(), InMemoryStatsReadModel(), FakeUnitOfWork(), clock=lambda: FINISHED_AT
    )
    app.dependency_overrides[get_get_workout] = lambda: GetWorkout(repo)
    app.dependency_overrides[get_list_workouts] = lambda: ListWorkouts(repo)
    app.dependency_overrides[get_get_current_workout] = lambda: GetCurrentWorkout(repo)
    yield repo
    app.dependency_overrides.clear()


@pytest.fixture
def client(repository: InMemoryWorkoutRepository) -> TestClient:
    return TestClient(app)


def test_start_workout_creates_workout(client: TestClient, repository: InMemoryWorkoutRepository) -> None:
    response = client.post("/workouts/start", json={"category": "run"})

    assert response.status_code == 201
    body = response.json()
    assert body["category"] == "run"
    assert body["status"] == "ACTIVE"
    assert body["id"] == repository.workouts[0].id
    assert repository.workouts[0].user_id == STUB_USER_ID


def test_start_workout_returns_409_when_workout_in_progress(
    client: TestClient, repository: InMemoryWorkoutRepository
) -> None:
    repository.workouts.append(make_workout(STUB_USER_ID, WorkoutStatus.ACTIVE))

    response = client.post("/workouts/start", json={"category": "run"})

    assert response.status_code == 409
    assert response.json() == {"detail": "You already have a workout in progress."}


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"category": "swim"},
        {"category": 1},
        {"category": "run", "user_id": 999},
    ],
)
def test_start_workout_rejects_invalid_body(client: TestClient, payload: dict[str, object]) -> None:
    response = client.post("/workouts/start", json=payload)

    assert response.status_code == 422


def test_get_workout_returns_workout(client: TestClient, repository: InMemoryWorkoutRepository) -> None:
    workout = make_workout(STUB_USER_ID, WorkoutStatus.ACTIVE)
    repository.workouts.append(workout)

    response = client.get(f"/workouts/{workout.id}")

    assert response.status_code == 200
    assert response.json()["id"] == workout.id
    assert response.json()["status"] == "ACTIVE"


def test_get_workout_returns_404_for_other_users_workout(
    client: TestClient, repository: InMemoryWorkoutRepository
) -> None:
    workout = make_workout(STUB_USER_ID + 1, WorkoutStatus.ACTIVE)
    repository.workouts.append(workout)

    response = client.get(f"/workouts/{workout.id}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Workout not found."}


def test_get_workout_returns_404_when_missing(client: TestClient) -> None:
    response = client.get("/workouts/999")

    assert response.status_code == 404


def test_list_workouts_returns_only_own_workouts(
    client: TestClient, repository: InMemoryWorkoutRepository
) -> None:
    own = make_workout(STUB_USER_ID, WorkoutStatus.FINISHED)
    other = replace(make_workout(STUB_USER_ID + 1, WorkoutStatus.ACTIVE), id=2)
    repository.workouts.extend([own, other])

    response = client.get("/workouts")

    assert response.status_code == 200
    assert [workout["id"] for workout in response.json()] == [own.id]


def test_list_workouts_returns_empty_list_when_user_has_no_workouts(client: TestClient) -> None:
    response = client.get("/workouts")

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("status", [WorkoutStatus.ACTIVE, WorkoutStatus.PAUSED])
def test_get_current_workout_returns_ongoing_workout(
    client: TestClient, repository: InMemoryWorkoutRepository, status: WorkoutStatus
) -> None:
    workout = make_workout(STUB_USER_ID, status)
    repository.workouts.append(workout)

    response = client.get("/workouts/current")

    assert response.status_code == 200
    assert response.json()["id"] == workout.id
    assert response.json()["status"] == status


@pytest.mark.parametrize(
    ("owner_id", "status"),
    [(STUB_USER_ID, WorkoutStatus.FINISHED), (STUB_USER_ID + 1, WorkoutStatus.ACTIVE)],
)
def test_get_current_workout_returns_null_without_own_ongoing_workout(
    client: TestClient, repository: InMemoryWorkoutRepository, owner_id: int, status: WorkoutStatus
) -> None:
    repository.workouts.append(make_workout(owner_id, status))

    response = client.get("/workouts/current")

    assert response.status_code == 200
    assert response.json() is None


def test_stop_workout_finishes_workout(client: TestClient, repository: InMemoryWorkoutRepository) -> None:
    workout = make_workout(STUB_USER_ID, WorkoutStatus.ACTIVE, category="run")
    repository.workouts.append(workout)

    response = client.post(f"/workouts/{workout.id}/stop")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "FINISHED"
    assert body["active_seconds"] == 600
    assert body["points"] == 30
    assert body["kcal"] == 110
    assert body["last_resumed_at"] is None
    assert body["finished_at"] is not None


def test_stop_workout_twice_returns_same_result(
    client: TestClient, repository: InMemoryWorkoutRepository
) -> None:
    workout = make_workout(STUB_USER_ID, WorkoutStatus.ACTIVE)
    repository.workouts.append(workout)

    first = client.post(f"/workouts/{workout.id}/stop")
    second = client.post(f"/workouts/{workout.id}/stop")

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json() == first.json()


def test_stop_expired_workout_twice_returns_cancelled(
    client: TestClient, repository: InMemoryWorkoutRepository
) -> None:
    workout = replace(
        make_workout(STUB_USER_ID, WorkoutStatus.ACTIVE), started_at=FINISHED_AT - timedelta(hours=12)
    )
    repository.workouts.append(workout)

    first = client.post(f"/workouts/{workout.id}/stop")
    second = client.post(f"/workouts/{workout.id}/stop")

    assert first.status_code == 200
    assert first.json()["status"] == "CANCELLED"
    assert second.status_code == 200
    assert second.json() == first.json()


@pytest.mark.parametrize("owner_id", [STUB_USER_ID + 1, None])
def test_stop_workout_returns_404_for_missing_or_foreign_workout(
    client: TestClient, repository: InMemoryWorkoutRepository, owner_id: int | None
) -> None:
    if owner_id is not None:
        repository.workouts.append(make_workout(owner_id, WorkoutStatus.ACTIVE))

    response = client.post("/workouts/1/stop")

    assert response.status_code == 404
    assert response.json() == {"detail": "Workout not found."}


def test_list_daily_stats_returns_only_own_days() -> None:
    stats = InMemoryStatsReadModel()
    stats.days[(STUB_USER_ID, date(2026, 1, 1))] = DailyStats(points=10, kcal=40, active_seconds=600)
    stats.days[(STUB_USER_ID + 1, date(2026, 1, 1))] = DailyStats(points=99, kcal=99, active_seconds=99)
    app.dependency_overrides[get_list_daily_stats] = lambda: ListDailyStats(stats)
    try:
        response = TestClient(app).get("/stats/daily")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == [{"day": "2026-01-01", "points": 10, "kcal": 40, "active_seconds": 600}]


def test_list_workouts_filters_by_day(client: TestClient, repository: InMemoryWorkoutRepository) -> None:
    today = make_workout(STUB_USER_ID, WorkoutStatus.FINISHED)
    tomorrow = replace(today, id=2, finished_at=today.started_at + timedelta(days=1))
    repository.workouts.extend([today, tomorrow])

    response = client.get("/workouts", params={"day": "2026-01-01"})

    assert response.status_code == 200
    assert [workout["id"] for workout in response.json()] == [today.id]


def test_list_workouts_rejects_invalid_day(client: TestClient) -> None:
    response = client.get("/workouts", params={"day": "not-a-date"})

    assert response.status_code == 422


def test_start_workout_with_speed_returns_it(client: TestClient) -> None:
    response = client.post("/workouts/start", json={"category": "bike", "speed_kmh": 18.5})

    assert response.status_code == 201
    assert response.json()["speed_kmh"] == 18.5


@pytest.mark.parametrize(
    "body",
    [
        {"category": "gym", "speed_kmh": 5},
        {"category": "run", "speed_kmh": 0},
        {"category": "run", "speed_kmh": -3},
        {"category": "bike", "speed_kmh": 80.1},
    ],
)
def test_start_workout_rejects_invalid_speed(
    client: TestClient, repository: InMemoryWorkoutRepository, body: dict[str, object]
) -> None:
    response = client.post("/workouts/start", json=body)

    assert response.status_code == 422
    assert repository.workouts == []


SQUAT_SET = {"exercise": "squat", "reps": 5, "weight_kg": 102.5}


def test_start_gym_workout_with_own_plan_returns_plan_id(client: TestClient) -> None:
    response = client.post("/workouts/start", json={"category": "gym", "plan_id": OWN_PLAN_ID})

    assert response.status_code == 201
    assert response.json()["plan_id"] == OWN_PLAN_ID


@pytest.mark.parametrize("plan_id", [FOREIGN_PLAN_ID, 999])
def test_start_workout_with_foreign_or_missing_plan_returns_404(
    client: TestClient, repository: InMemoryWorkoutRepository, plan_id: int
) -> None:
    response = client.post("/workouts/start", json={"category": "gym", "plan_id": plan_id})

    assert response.status_code == 404
    assert repository.workouts == []


def test_start_workout_with_plan_rejects_other_category(client: TestClient) -> None:
    response = client.post("/workouts/start", json={"category": "run", "plan_id": OWN_PLAN_ID})

    assert response.status_code == 422


def test_log_set_returns_201_with_next_set_number(
    client: TestClient, repository: InMemoryWorkoutRepository
) -> None:
    repository.workouts.append(make_workout(STUB_USER_ID, WorkoutStatus.ACTIVE, "gym"))

    first = client.post("/workouts/1/sets", json=SQUAT_SET)
    second = client.post("/workouts/1/sets", json=SQUAT_SET)

    assert first.status_code == second.status_code == 201
    assert first.json() == {**SQUAT_SET, "set_number": 1}
    assert second.json() == {**SQUAT_SET, "set_number": 2}


def test_log_set_returns_404_for_missing_or_foreign_workout(
    client: TestClient, repository: InMemoryWorkoutRepository
) -> None:
    repository.workouts.append(make_workout(STUB_USER_ID + 1, WorkoutStatus.ACTIVE, "gym"))

    assert client.post("/workouts/1/sets", json=SQUAT_SET).status_code == 404
    assert client.post("/workouts/999/sets", json=SQUAT_SET).status_code == 404


@pytest.mark.parametrize(
    "workout",
    [
        make_workout(STUB_USER_ID, WorkoutStatus.ACTIVE, "run"),
        make_workout(STUB_USER_ID, WorkoutStatus.FINISHED, "gym"),
        make_workout(STUB_USER_ID, WorkoutStatus.CANCELLED, "gym"),
    ],
)
def test_log_set_returns_409_when_not_allowed(
    client: TestClient, repository: InMemoryWorkoutRepository, workout: Workout
) -> None:
    repository.workouts.append(workout)

    assert client.post("/workouts/1/sets", json=SQUAT_SET).status_code == 409


@pytest.mark.parametrize(
    "change", [{"exercise": "yoga"}, {"reps": 0}, {"weight_kg": -1}, {"weight_kg": 1.234}, {"set_number": 9}]
)
def test_log_set_rejects_invalid_body(client: TestClient, change: dict[str, object]) -> None:
    assert client.post("/workouts/1/sets", json={**SQUAT_SET, **change}).status_code == 422


def test_list_sets_returns_logged_sets(client: TestClient, repository: InMemoryWorkoutRepository) -> None:
    repository.workouts.append(make_workout(STUB_USER_ID, WorkoutStatus.ACTIVE, "gym"))
    client.post("/workouts/1/sets", json=SQUAT_SET)

    response = client.get("/workouts/1/sets")

    assert response.status_code == 200
    assert response.json() == [{**SQUAT_SET, "set_number": 1}]


def test_list_sets_returns_404_for_missing_or_foreign_workout(
    client: TestClient, repository: InMemoryWorkoutRepository
) -> None:
    repository.workouts.append(make_workout(STUB_USER_ID + 1, WorkoutStatus.ACTIVE, "gym"))

    assert client.get("/workouts/1/sets").status_code == 404
    assert client.get("/workouts/999/sets").status_code == 404


def test_summary_returns_totals_and_previous_values(
    client: TestClient, repository: InMemoryWorkoutRepository
) -> None:
    previous = make_workout(STUB_USER_ID, WorkoutStatus.ACTIVE, "gym", plan_id=OWN_PLAN_ID)
    repository.workouts.append(previous)
    client.post("/workouts/1/sets", json={**SQUAT_SET, "weight_kg": 100})
    client.post("/workouts/1/stop")
    current = make_workout(STUB_USER_ID, WorkoutStatus.ACTIVE, "gym", workout_id=2, plan_id=OWN_PLAN_ID)
    repository.workouts.append(replace(current, started_at=NOW + timedelta(days=1)))
    client.post("/workouts/2/sets", json=SQUAT_SET)
    client.post("/workouts/2/sets", json={**SQUAT_SET, "reps": 3, "weight_kg": 110})

    response = client.get("/workouts/2/summary")

    assert response.status_code == 200
    assert response.json() == [
        {
            "exercise": "squat",
            "current": {"sets": 2, "total_reps": 8, "volume_kg": 842.5, "max_weight_kg": 110},
            "previous": {"sets": 1, "total_reps": 5, "volume_kg": 500, "max_weight_kg": 100},
        }
    ]


def test_summary_returns_404_for_missing_or_foreign_workout(
    client: TestClient, repository: InMemoryWorkoutRepository
) -> None:
    repository.workouts.append(make_workout(STUB_USER_ID + 1, WorkoutStatus.ACTIVE, "gym"))

    assert client.get("/workouts/1/summary").status_code == 404
    assert client.get("/workouts/999/summary").status_code == 404
