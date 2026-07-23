import json
import logging

import pytest

from components.agents.retrieval.agent import RetrievalAgent
from components.retrieval.service import RetrievalService
from components.tools.retrieval import TargetedRetrievalTool
from core.state import state
from db.session import AsyncSessionLocal

logger = logging.getLogger(__name__)


QUESTION = (
    "tell me all the roles in the project, "
    "how universities, ambassadors are created/registered "
    "and also who manages all these things. "
    "who can create university. "
    "how many people can be there in one university "
    "(like ambassadors, leads etc are there)"
)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_retrieval_agent_run(test_app):

    logger.info("=" * 100)
    logger.info("Starting RetrievalAgent Integration Test")
    logger.info("=" * 100)

    async with AsyncSessionLocal() as db:#get_db

        retrieval_service = RetrievalService(
            db=db,
            embedding_model=state.embedding_model,
            cross_encoder_model=state.cross_encoder_model,
            qdrant=state.qdrant,
            cache=state.cache,
        )

        targeted_tool = TargetedRetrievalTool(
            db=db,
        )

        agent = RetrievalAgent(
            retrieval_service=retrieval_service,
            targeted_tool=targeted_tool,
            llm=state.llm,
        )

        logger.info("Question:")
        logger.info(QUESTION)

        response = await agent.run(
            question=QUESTION,
            repository_id=1,
            top_k=20,
            max_iterations=2,
        )

        logger.info("=" * 100)
        logger.info("Final Response")
        logger.info("=" * 100)

        logger.info(
            json.dumps(
                response.model_dump(),
                indent=2,
                default=str,
            )
        )

        logger.info("=" * 100)

        assert response is not None
        assert response.answer
        assert response.context is not None
        assert response.iteration <= 2

        logger.info("RetrievalAgent integration test passed.")