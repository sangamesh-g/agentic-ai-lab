import json
import logging

import pytest

from pipelines.hybrid.pipeline import HybridPipeline
from core.state import state
from db.session import get_db

logger = logging.getLogger(__name__)

QUESTION = (
    "tell me all the roles in the project, "
    "how universities are created, "
    "who manages ambassadors"
)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_hybrid_pipeline(test_app):

    logger.info("=" * 100)
    logger.info("Starting Hybrid Pipeline Integration Test")
    logger.info("=" * 100)

    async for db in get_db():

        pipeline = HybridPipeline(
            db=db,
            embedding_model=state.embedding_model,
            encoder_model=state.cross_encoder_model,
            llm_service=state.llm,
            client=state.qdrant,
        )

        response = await pipeline.run(
            repository_id=1,
            question=QUESTION,
            top_k=20,
        )

        logger.info("=" * 100)
        logger.info("Pipeline Response")
        logger.info("=" * 100)

        logger.info(
            json.dumps(
                response.model_dump(),
                indent=2,
                default=str,
            )
        )

        assert response is not None
        assert response.answer
        assert response.context is not None
        assert len(response.context.chunks) > 0

        logger.info("Hybrid Pipeline integration test passed.")