import unicodedata

from app.users.domain.errors import PasswordPolicyViolation

PASSWORD_MIN_LENGTH = 15
PASSWORD_MAX_LENGTH = 128

# To remove and use external APi or something other
COMMON_PASSWORDS = frozenset(
    {
        "123456789012345",
        "1234567890123456",
        "12345678901234567890",
        "098765432109876",
        "111111111111111",
        "000000000000000",
        "aaaaaaaaaaaaaaa",
        "qwertyuiopasdfg",
        "qwertyuiopasdfgh",
        "qwertyuiopasdfghjkl",
        "qwertyuiop123456",
        "1qaz2wsx3edc4rfv",
        "1q2w3e4r5t6y7u8i",
        "zaq12wsxcde34rfv",
        "passwordpassword",
        "password1234567",
        "password12345678",
        "password123456789",
        "mypasswordispassword",
        "iloveyouiloveyou",
        "letmeinletmein1",
        "welcomewelcome1",
        "administrator123",
        "changemechangeme",
        "trustno1trustno1",
        "correcthorsebatterystaple",
        "thequickbrownfox",
        "abcdefghijklmnop",
        "abcdefghijklmno",
        "abc123abc123abc",
        "haslohaslohaslo",
        "haslo1234567890",
        "zaq1@wsxcde3$rfv",
        "qwerty123456789",
        "asdfghjklasdfgh",
    }
)


def normalize_password(password: str) -> str:
    return unicodedata.normalize("NFKC", password)


def ensure_password_allowed(password: str, email: str) -> None:
    length = len(password)
    if length < PASSWORD_MIN_LENGTH:
        raise PasswordPolicyViolation(f"Password must be at least {PASSWORD_MIN_LENGTH} characters long.")
    if length > PASSWORD_MAX_LENGTH:
        raise PasswordPolicyViolation(f"Password must be at most {PASSWORD_MAX_LENGTH} characters long.")

    candidate = password.casefold()
    if candidate in COMMON_PASSWORDS:
        raise PasswordPolicyViolation("This password is too common. Choose a different one.")
    if candidate in _context_words(email):
        raise PasswordPolicyViolation("Password must not be your email address.")


def _context_words(email: str) -> frozenset[str]:
    normalized_email = email.casefold()
    local_part = normalized_email.split("@", 1)[0]
    return frozenset({normalized_email, local_part})
