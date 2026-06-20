from contextlib import asynccontextmanager

from fastapi import FastAPI

from core.config import settings
from core.state import state

from redis.asyncio import Redis
from core.redis import create_redis_client
from db.session import engine
from pathlib import Path


@asynccontextmanager
async def lifespan(app: FastAPI):

    try:

        if not settings.jwt_public_key:
            raise RuntimeError(
                "JWT_PUBLIC_KEY is not configured"
            )

        state.public_key = settings.jwt_public_key

        # print("Public key loaded")
        app.state.redis = create_redis_client()

        Path(
            settings.repo_dir
        ).mkdir(
            parents=True,
            exist_ok=True,
        )

    except Exception as exc:

        print(f"Failed loading public key: {exc}")
        raise

    yield

    await app.state.redis.close()
    await engine.dispose()

    print("Application shutdown")