import asyncio
from collections.abc import Iterator
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.plans.dependencies import get_plan_repository
from app.plans.plan import Plan, PlanExercise
from app.shared.auth import STUB_USER_ID
from tests.fakes import InMemoryPlanRepository

OTHER_USER_ID = STUB_USER_ID + 1
SQUAT = {"exercise": "squat", "target_sets": 5, "target_reps": 5, "target_weight_kg": 102.5}
PULL_UP = {"exercise": "pull_up", "target_sets": 3, "target_reps": 8}


@pytest.fixture
def plans() -> Iterator[InMemoryPlanRepository]:
    repo = InMemoryPlanRepository()
    app.dependency_overrides[get_plan_repository] = lambda: repo
    yield repo
    app.dependency_overrides.clear()


@pytest.fixture
def client(plans: InMemoryPlanRepository) -> TestClient:
    return TestClient(app)


def add_plan(plans: InMemoryPlanRepository, user_id: int) -> Plan:
    exercises = [PlanExercise("squat", target_sets=5, target_reps=5, target_weight_kg=Decimal("100"))]
    return asyncio.run(plans.add(user_id, "Push", exercises))


def test_create_plan_returns_exercises_in_order(client: TestClient, plans: InMemoryPlanRepository) -> None:
    response = client.post("/plans", json={"name": "  Full body ", "exercises": [SQUAT, PULL_UP]})

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Full body"
    assert body["exercises"] == [
        {"position": 1, **SQUAT},
        {"position": 2, **PULL_UP, "target_weight_kg": None},
    ]
    assert plans.plans[body["id"]].user_id == STUB_USER_ID


@pytest.mark.parametrize("count", [1, 20])
def test_create_plan_accepts_exercise_count_limits(client: TestClient, count: int) -> None:
    response = client.post("/plans", json={"name": "Plan", "exercises": [SQUAT] * count})

    assert response.status_code == 201


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "exercises": [SQUAT]},
        {"name": "   ", "exercises": [SQUAT]},
        {"name": "x" * 51, "exercises": [SQUAT]},
        {"name": "Plan", "exercises": []},
        {"name": "Plan", "exercises": [SQUAT] * 21},
        {"name": "Plan", "exercises": [{**SQUAT, "exercise": "yoga"}]},
        {"name": "Plan", "exercises": [{**SQUAT, "target_sets": 0}]},
        {"name": "Plan", "exercises": [{**SQUAT, "target_reps": 0}]},
        {"name": "Plan", "exercises": [{**SQUAT, "target_weight_kg": -1}]},
        {"name": "Plan", "exercises": [SQUAT], "user_id": 2},
    ],
)
def test_create_plan_rejects_invalid_body(client: TestClient, payload: dict[str, object]) -> None:
    assert client.post("/plans", json=payload).status_code == 422


def test_list_plans_returns_only_own_plans(client: TestClient, plans: InMemoryPlanRepository) -> None:
    own = add_plan(plans, STUB_USER_ID)
    add_plan(plans, OTHER_USER_ID)

    response = client.get("/plans")

    assert response.status_code == 200
    assert [plan["id"] for plan in response.json()] == [own.id]


def test_get_plan_returns_own_plan(client: TestClient, plans: InMemoryPlanRepository) -> None:
    plan = add_plan(plans, STUB_USER_ID)

    response = client.get(f"/plans/{plan.id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Push"


def test_delete_plan_removes_own_plan(client: TestClient, plans: InMemoryPlanRepository) -> None:
    plan = add_plan(plans, STUB_USER_ID)

    assert client.delete(f"/plans/{plan.id}").status_code == 204
    assert client.get(f"/plans/{plan.id}").status_code == 404


@pytest.mark.parametrize("method", ["GET", "DELETE"])
def test_other_users_or_missing_plan_returns_404(
    client: TestClient, plans: InMemoryPlanRepository, method: str
) -> None:
    foreign = add_plan(plans, OTHER_USER_ID)

    assert client.request(method, f"/plans/{foreign.id}").status_code == 404
    assert client.request(method, "/plans/999").status_code == 404
    assert foreign.id in plans.plans
