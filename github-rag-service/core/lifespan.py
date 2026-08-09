from contextlib import asynccontextmanager

from fastapi import FastAPI

from core.config import settings
from core.state import state
from core.models import load_embedding_model,load_cross_encoder_model
from core.qdrant import create_qdrant_client
from core.logging import configure_logging
import logging
from core.cache import Cache
from db.session import engine
from pathlib import Path
from core.llm import LLMService
from core.fakellm import FakeLLM
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from core.tracing import create_tracing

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

        state.cache = Cache()
        await state.cache.initialize()
        await state.cache.load_fake_llm_responses()

        Path(
            settings.repo_dir
        ).mkdir(
            parents=True,
            exist_ok=True,
        )

        if settings.fake_llm:
            state.llm = FakeLLM()
        else:
            state.llm = LLMService()
        state.embedding_model = await load_embedding_model()
        state.cross_encoder_model = await load_cross_encoder_model()

        state.qdrant = create_qdrant_client()

        state.tracing = create_tracing()

        logger.info("checkpointer_url: %s", settings.checkpointer_url)

        # async with AsyncPostgresSaver.from_conn_string(
        #     settings.checkpointer_url,
        # ) as checkpointer:
            
        #     import asyncio
           
        #     loop = asyncio.get_running_loop()

        #     logger.info(
        #         "Loop type: %s",
        #         type(loop).__name__,
        #     )

        #     await checkpointer.setup()

        #     state.checkpointer = checkpointer
        state.checkpointer = None

    except Exception as exc:

        logger.error(f"Failed loading public key: {exc}")
        raise

    logger.info("🚀 Lifespan startup completed")

    yield

    if state.checkpointer is not None:
        await state.checkpointer.close()

    await engine.dispose()

    if state.cache:
        await state.cache.close()

    if state.qdrant:
        await state.qdrant.close()

    logger.info("Application shutdown")