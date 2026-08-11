import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from core.cache import Cache
from core.config import settings
from core.llm import LLMService
from core.fakellm import FakeLLM
from core.logging import configure_logging
from core.models import (
    load_cross_encoder_model,
    load_embedding_model,
)
from core.qdrant import create_qdrant_client
from core.state import state
from core.tracing import create_tracing
from db.session import engine
from domain.parsing.service import CodeParserService
import asyncio

logger = logging.getLogger(__name__)


def is_proactor_event_loop(
    loop: asyncio.AbstractEventLoop,
) -> bool:
    """
    Detect whether the currently running event loop is
    a Windows-style ProactorEventLoop without checking
    the operating system directly.

    We intentionally use the event-loop implementation
    rather than sys.platform.
    """

    return (
        loop.__class__.__name__
        == "ProactorEventLoop"
    )

@asynccontextmanager
async def lifespan(app: FastAPI):

    try:
        configure_logging()

        logger.info(
            "Starting up application"
        )

        # --------------------------------------------------------------
        # JWT
        # --------------------------------------------------------------

        if not settings.jwt_public_key:
            raise RuntimeError(
                "JWT_PUBLIC_KEY is not configured"
            )

        app.state.public_key = (
            settings.jwt_public_key
        )

        # --------------------------------------------------------------
        # Cache
        # --------------------------------------------------------------

        state.cache = Cache()

        await state.cache.initialize()

        await state.cache.load_fake_llm_responses()

        # --------------------------------------------------------------
        # Repository directory
        # --------------------------------------------------------------

        Path(
            settings.repo_dir
        ).mkdir(
            parents=True,
            exist_ok=True,
        )

        # --------------------------------------------------------------
        # LLM
        # --------------------------------------------------------------

        if settings.fake_llm:
            state.llm = FakeLLM()

        else:
            state.llm = LLMService()

        # --------------------------------------------------------------
        # Embedding models
        # --------------------------------------------------------------

        state.embedding_model = (
            await load_embedding_model()
        )

        state.cross_encoder_model = (
            await load_cross_encoder_model()
        )

        # --------------------------------------------------------------
        # Qdrant
        # --------------------------------------------------------------

        state.qdrant = (
            create_qdrant_client()
        )

        # --------------------------------------------------------------
        # Tracing
        # --------------------------------------------------------------

        state.tracing = create_tracing()

        # --------------------------------------------------------------
        #  Code parser
        # --------------------------------------------------------------

        state.code_parser = CodeParserService()

        # --------------------------------------------------------------
        # LangGraph checkpointer
        # --------------------------------------------------------------

        loop = asyncio.get_running_loop()

        if is_proactor_event_loop(loop):

            logger.warning(
                "Windows detected. "
                "Skipping AsyncPostgresSaver because "
                "Psycopg async connections are incompatible "
                "with Windows ProactorEventLoop."
            )


        else:

            logger.info(
                "Initializing PostgreSQL checkpointer: %s",
                settings.checkpointer_url,
            )

            async with AsyncPostgresSaver.from_conn_string(
                settings.checkpointer_url,
            ) as checkpointer:

                await checkpointer.setup()

                state.checkpointer = (
                    checkpointer
                )

                logger.info(
                    "PostgreSQL checkpointer initialized."
                )

                # ------------------------------------------------------
                # IMPORTANT
                # ------------------------------------------------------
                # The application must remain alive while this
                # context manager owns the checkpointer.
                # ------------------------------------------------------

                logger.info(
                    "🚀 Lifespan startup completed"
                )

                yield

                logger.info(
                    "Shutting down application"
                )

                state.checkpointer = None

                await engine.dispose()

                if state.cache:
                    await state.cache.close()

                if state.qdrant:
                    await state.qdrant.close()

                logger.info(
                    "Application shutdown"
                )

                return

        # --------------------------------------------------------------
        # Windows / no checkpointer path
        # --------------------------------------------------------------

        logger.info(
            "🚀 Lifespan startup completed"
        )

        yield

    except Exception as exc:

        logger.exception(
            "Application startup failed: %s",
            exc,
        )

        raise

    finally:

        # --------------------------------------------------------------
        # Cleanup
        # --------------------------------------------------------------

        if state.checkpointer is not None:
            state.checkpointer = None

        await engine.dispose()

        if state.cache:
            await state.cache.close()

            state.cache = None

        if state.qdrant:
            await state.qdrant.close()

            state.qdrant = None

        logger.info(
            "Application shutdown"
        )