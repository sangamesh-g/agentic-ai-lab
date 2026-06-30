from contextlib import asynccontextmanager

from fastapi import FastAPI

from core.config import settings
from core.state import state
from core.embeddings import load_embedding_model
from core.qdrant import create_qdrant_client

from redis.asyncio import Redis
from core.redis import create_redis_client
from db.session import engine
from pathlib import Path

# The key is that app.state already exists inside FastAPI—you don't create or assign it yourself.

@asynccontextmanager
async def lifespan(app: FastAPI):

    try:

        print("🚀 Lifespan startup")

        if not settings.jwt_public_key:
            raise RuntimeError(
                "JWT_PUBLIC_KEY is not configured"
            )

        app.state.public_key = settings.jwt_public_key

        # print("Public key loaded")
        app.state.redis = create_redis_client()
        # print("Redis client created",app.state.redis)

        Path(
            settings.repo_dir
        ).mkdir(
            parents=True,
            exist_ok=True,
        )

        app.state.embedding_model = await load_embedding_model()

        app.state.qdrant = create_qdrant_client()

    except Exception as exc:

        print(f"Failed loading public key: {exc}")
        raise

    print("🚀 Lifespan startup completed")

    yield

    await app.state.redis.close()
    await engine.dispose()
    app.state.qdrant.close()

    print("Application shutdown")