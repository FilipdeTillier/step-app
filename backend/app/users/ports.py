from collections.abc import Callable
from typing import Protocol

PasswordHasher = Callable[[str], str]


class UserRepository(Protocol):
    async def email_exists(self, email: str) -> bool: ...

    async def add(self, email: str, password_hash: str) -> int: ...


class UnitOfWork(Protocol):
    async def commit(self) -> None: ...
