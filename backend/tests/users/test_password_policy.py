import pytest

from app.users.domain.errors import PasswordPolicyViolation
from app.users.domain.password_policy import (
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    ensure_password_allowed,
    normalize_password,
)

EMAIL = "jan@example.com"


@pytest.mark.parametrize(
    "password",
    [
        "x" * PASSWORD_MIN_LENGTH,
        "y" * PASSWORD_MAX_LENGTH,
        "all lowercase and spaces",
        "zażółć gęślą jaźń",
        "🏃‍♂️ biegam codziennie rano",
    ],
    ids=["min-length", "max-length", "no-composition-rules", "unicode", "emoji"],
)
def test_accepts_password_matching_policy(password: str) -> None:
    ensure_password_allowed(password, EMAIL)


@pytest.mark.parametrize(
    "password",
    ["x" * (PASSWORD_MIN_LENGTH - 1), "x" * (PASSWORD_MAX_LENGTH + 1)],
    ids=["too-short", "too-long"],
)
def test_rejects_password_with_wrong_length(password: str) -> None:
    with pytest.raises(PasswordPolicyViolation):
        ensure_password_allowed(password, EMAIL)


def test_counts_unicode_characters_not_bytes() -> None:
    password = "ż" * PASSWORD_MIN_LENGTH

    assert len(password.encode("utf-8")) > PASSWORD_MIN_LENGTH
    ensure_password_allowed(password, EMAIL)


@pytest.mark.parametrize("password", ["passwordpassword", "PasswordPassword", "123456789012345"])
def test_rejects_common_password(password: str) -> None:
    with pytest.raises(PasswordPolicyViolation, match="too common"):
        ensure_password_allowed(password, EMAIL)


@pytest.mark.parametrize(
    "password",
    ["jan.kowalski.runner@example.com", "Jan.Kowalski.Runner"],
    ids=["whole-email", "email-local-part"],
)
def test_rejects_password_equal_to_email(password: str) -> None:
    with pytest.raises(PasswordPolicyViolation, match="email"):
        ensure_password_allowed(password, "jan.kowalski.runner@example.com")


def test_normalize_password_unifies_unicode_forms() -> None:
    composed = "\u00e9" * PASSWORD_MIN_LENGTH
    decomposed = "e\u0301" * PASSWORD_MIN_LENGTH

    assert normalize_password(composed) == normalize_password(decomposed)
