from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.plans.postgres.repositories import PostgresPlanRepository
from app.shared.db import get_session


def get_plan_repository(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> PostgresPlanRepository:
    return PostgresPlanRepository(session)
