from contextlib import asynccontextmanager

from fastapi import FastAPI

from core.config import settings
from core.state import state
from core.models import load_embedding_model,load_cross_encoder_model
from core.qdrant import create_qdrant_client
from core.logging import configure_logging
import logging
from redis.asyncio import Redis
from core.redis import create_redis_client
from db.session import engine
from pathlib import Path
from llm import LLMService

# The key is that app.state already exists inside FastAPI—you don't create or assign it yourself.


logger = logging.getLogger(__name__)
@asynccontextmanager
async def lifespan(app: FastAPI):

    try:

        configure_logging()
        logger.info("Starting up application")


        if not settings.jwt_public_key:
            raise RuntimeError(
                "JWT_PUBLIC_KEY is not configured"
            )

        app.state.public_key = settings.jwt_public_key

        # print("Public key loaded")
        state.redis = create_redis_client()
        # print("Redis client created",app.state.redis)

        Path(
            settings.repo_dir
        ).mkdir(
            parents=True,
            exist_ok=True,
        )

        state.llm = LLMService()
        state.embedding_model = await load_embedding_model()
        state.cross_encoder_model = await load_cross_encoder_model()

        state.qdrant = await create_qdrant_client()

    except Exception as exc:

        logger.error(f"Failed loading public key: {exc}")
        raise

    logger.info("🚀 Lifespan startup completed")

    yield

    await engine.dispose()
    if state.llm:
        await state.llm.close()

    if state.redis:
        await state.redis.close()

    if state.qdrant:
        await state.qdrant.close()

    logger.info("Application shutdown")