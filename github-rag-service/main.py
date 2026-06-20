from fastapi import FastAPI

from api.routes.auth import router as auth_router
from api.routes.health import router as health_router

from core.config import settings
from core.lifespan import lifespan


app = FastAPI(
    title=settings.app_name,
    lifespan=lifespan,
)

app.include_router(health_router)
app.include_router(auth_router)

from domain.repositories.routes import router as repository_router

app.include_router(repository_router)