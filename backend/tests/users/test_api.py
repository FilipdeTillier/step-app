from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.users.commands import RegisterUser
from app.users.dependencies import get_register_user
from app.users.schemas import CreateUserRequest
from tests.fakes import FakeUnitOfWork, InMemoryUserRepository, fake_hash_password

VALID_PASSWORD = "dlugie haslo do biegania"


@pytest.fixture
def repository() -> Iterator[InMemoryUserRepository]:
    repo = InMemoryUserRepository()
    app.dependency_overrides[get_register_user] = lambda: RegisterUser(
        repo, FakeUnitOfWork(), fake_hash_password
    )
    yield repo
    app.dependency_overrides.clear()


@pytest.fixture
def client(repository: InMemoryUserRepository) -> TestClient:
    return TestClient(app)


def test_create_user_accepts_valid_data(client: TestClient, repository: InMemoryUserRepository) -> None:
    response = client.post("/users/register", json={"email": "jan@example.com", "password": VALID_PASSWORD})

    assert response.status_code == 201
    assert response.json() == {"email": "jan@example.com"}
    assert "jan@example.com" in repository.users


def test_create_user_does_not_return_password(client: TestClient) -> None:
    response = client.post("/users/register", json={"email": "jan@example.com", "password": VALID_PASSWORD})

    assert "password" not in response.json()


def test_create_user_returns_409_when_email_exists(client: TestClient) -> None:
    client.post("/users/register", json={"email": "jan@example.com", "password": VALID_PASSWORD})

    response = client.post("/users/register", json={"email": "Jan@example.com", "password": VALID_PASSWORD})

    assert response.status_code == 409
    assert response.json() == {"detail": "An account with this email already exists."}


@pytest.mark.parametrize(
    "password",
    ["secret123", "x" * 129, "passwordpassword"],
    ids=["password-too-short", "password-too-long", "common-password"],
)
def test_create_user_rejects_password_against_policy(
    client: TestClient, repository: InMemoryUserRepository, password: str
) -> None:
    response = client.post("/users/register", json={"email": "jan@example.com", "password": password})

    assert response.status_code == 422
    assert repository.users == {}


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "not-an-email", "password": VALID_PASSWORD},
        {"email": "jan@example.com"},
        {"password": VALID_PASSWORD},
        {"email": "jan@example.com", "password": VALID_PASSWORD, "user_id": 5},
    ],
    ids=["invalid-email", "no-password", "no-email", "extra-field"],
)
def test_create_user_rejects_invalid_data(client: TestClient, payload: dict[str, object]) -> None:
    response = client.post("/users/register", json=payload)

    assert response.status_code == 422


def test_request_repr_hides_password() -> None:
    request = CreateUserRequest(email="jan@example.com", password=VALID_PASSWORD)

    assert VALID_PASSWORD not in repr(request)
    assert VALID_PASSWORD not in str(request.model_dump())
