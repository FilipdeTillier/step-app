from fastapi import FastAPI

from app.plans.api import router as plans_router
from app.users.api import router as users_router
from app.workouts.api import router as workouts_router
from app.workouts.api import stats_router

# Composition root: tu później złożysz use case'y z adapterami i podepniesz routery.
app = FastAPI(title="Step app API")
app.include_router(users_router)
app.include_router(plans_router)
app.include_router(workouts_router)
app.include_router(stats_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
