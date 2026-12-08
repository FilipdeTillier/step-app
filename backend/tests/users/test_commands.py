import pytest
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.users.commands import RegisterUser
from app.users.domain.errors import EmailAlreadyTaken, PasswordPolicyViolation
from app.users.password_hashing import hash_password
from tests.fakes import FakeUnitOfWork, InMemoryUserRepository, fake_hash_password

VALID_PASSWORD = "dlugie haslo do biegania"


async def test_register_user_stores_hashed_password_and_commits() -> None:
    repo = InMemoryUserRepository()
    uow = FakeUnitOfWork()

    email = await RegisterUser(repo, uow, fake_hash_password).execute("jan@example.com", VALID_PASSWORD)

    assert email == "jan@example.com"
    assert repo.users == {"jan@example.com": f"hashed:{VALID_PASSWORD}"}
    assert uow.committed


async def test_register_user_normalizes_email() -> None:
    repo = InMemoryUserRepository()

    email = await RegisterUser(repo, FakeUnitOfWork(), fake_hash_password).execute(
        "Jan@Example.COM", VALID_PASSWORD
    )

    assert email == "jan@example.com"
    assert "jan@example.com" in repo.users


@pytest.mark.parametrize("email", ["jan@example.com", "JAN@example.com"])
async def test_register_user_fails_when_email_taken(email: str) -> None:
    repo = InMemoryUserRepository(["jan@example.com"])
    uow = FakeUnitOfWork()

    with pytest.raises(EmailAlreadyTaken):
        await RegisterUser(repo, uow, fake_hash_password).execute(email, VALID_PASSWORD)

    assert repo.users == {"jan@example.com": "existing-hash"}
    assert not uow.committed


async def test_register_user_rejects_weak_password() -> None:
    repo = InMemoryUserRepository()
    uow = FakeUnitOfWork()

    with pytest.raises(PasswordPolicyViolation):
        await RegisterUser(repo, uow, fake_hash_password).execute("jan@example.com", "short")

    assert repo.users == {}
    assert not uow.committed


def test_hash_password_uses_argon2id_with_owasp_parameters() -> None:
    password_hash = hash_password(VALID_PASSWORD)

    assert password_hash.startswith("$argon2id$v=19$m=19456,t=2,p=1$")
    assert VALID_PASSWORD not in password_hash


def test_hash_password_is_salted_and_verifiable() -> None:
    first = hash_password(VALID_PASSWORD)
    second = hash_password(VALID_PASSWORD)

    assert first != second
    assert PasswordHasher().verify(first, VALID_PASSWORD)
    with pytest.raises(VerifyMismatchError):
        PasswordHasher().verify(first, "inne dlugie haslo xyz")

