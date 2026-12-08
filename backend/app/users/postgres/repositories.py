from sqlalchemy import exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.users.domain.errors import EmailAlreadyTaken
from app.users.postgres.models import User


class PostgresUserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def email_exists(self, email: str) -> bool:
        stmt = select(exists().where(User.email == email))
        result = await self._session.execute(stmt)
        return bool(result.scalar())

    async def add(self, email: str, password_hash: str) -> int:
        row = User(email=email, password_hash=password_hash)
        self._session.add(row)
        try:
            await self._session.flush()
        except IntegrityError as e:
            if "uq_users_email" in str(e.orig):
                raise EmailAlreadyTaken(email) from e
            raise
        return row.id
