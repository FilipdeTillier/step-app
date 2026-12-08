from app.users.domain.email import normalize_email
from app.users.domain.errors import EmailAlreadyTaken
from app.users.domain.password_policy import ensure_password_allowed, normalize_password
from app.users.ports import PasswordHasher, UnitOfWork, UserRepository


class RegisterUser:
    def __init__(self, users: UserRepository, uow: UnitOfWork, hash_password: PasswordHasher) -> None:
        self._users = users
        self._uow = uow
        self._hash_password = hash_password

    async def execute(self, email: str, password: str) -> str:
        email = normalize_email(email)
        password = normalize_password(password)
        ensure_password_allowed(password, email)
        if await self._users.email_exists(email):
            raise EmailAlreadyTaken(email)
        await self._users.add(email, self._hash_password(password))
        await self._uow.commit()
        return email
