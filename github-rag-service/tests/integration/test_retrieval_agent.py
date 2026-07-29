import json
import logging

import pytest

from components.agents.retrieval.agent import RetrievalAgent
from components.retrieval.service import RetrievalService
from core.state import state
from db.session import get_db
from tests.conftest import question_project_roles

logger = logging.getLogger(__name__)

QUESTION = question_project_roles()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_retrieval_agent_run():

    logger.info("=" * 100)
    logger.info("Starting RetrievalAgent Integration Test")
    logger.info("=" * 100)

    async for db in get_db():

        retrieval_service = RetrievalService(
            db=db,
            embedding_model=state.embedding_model,
            model=state.cross_encoder_model,
            client=state.qdrant,
        )

        agent = RetrievalAgent(
            retrieval_service=retrieval_service,
            db=db,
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

        # logger.info(
        #     json.dumps(
        #         response.model_dump(),
        #         indent=2,
        #         default=str,
        #     )
        # )

        assert response is not None
        assert response.answer is not None
        assert response.context is not None
        assert response.iteration <= 2

        logger.info("RetrievalAgent integration test passed.")

        break