import asyncio

from app.shared.db import get_engine, get_session_factory
from app.workouts.commands import CancelExpiredWorkouts
from app.workouts.dependencies import utc_now
from app.workouts.postgres.repositories import PostgresWorkoutRepository
from app.workouts.postgres.unit_of_work import PostgresUnitOfWork


async def main() -> None:
    async with get_session_factory()() as session:
        use_case = CancelExpiredWorkouts(
            workouts=PostgresWorkoutRepository(session),
            uow=PostgresUnitOfWork(session),
            clock=utc_now,
        )
        cancelled = await use_case.execute()
    await get_engine().dispose()
    print(f"Cancelled expired workouts: {cancelled}")


if __name__ == "__main__":
    asyncio.run(main())
