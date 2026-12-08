from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.db import get_session
from app.users.commands import RegisterUser
from app.users.password_hashing import hash_password
from app.users.postgres.repositories import PostgresUserRepository
from app.workouts.postgres.unit_of_work import PostgresUnitOfWork


def get_register_user(session: Annotated[AsyncSession, Depends(get_session)]) -> RegisterUser:
    return RegisterUser(PostgresUserRepository(session), PostgresUnitOfWork(session), hash_password)
