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
from evaluation.routes import router as evaluation_router
from pipelines.agent_routes import router as agent_router
from pipelines.routes import router as pipeline_router

app.include_router(repository_router)
app.include_router(pipeline_router)
app.include_router(agent_router)
app.include_router(evaluation_router)

import traceback

from fastapi.requests import Request
from fastapi.responses import JSONResponse


@app.exception_handler(Exception)
async def unhandled_exception_handler(
    request: Request,
    exc: Exception,
):
    traceback.print_exc()

    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error.",
        },
    )
