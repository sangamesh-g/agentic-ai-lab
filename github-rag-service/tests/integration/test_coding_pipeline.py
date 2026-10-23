import logging

import pytest

from core.state import state
from db.session import get_db

from pipelines.coding.pipelines import CodingPipeline
from pipelines.coding.nodes import CodingNodes

from components.retrieval.service import RetrievalService
from components.agents.planner.agent import PlannerAgent
from components.agents.coding.agent import CodingAgent
from components.agents.executor.service import ExecutorService
from components.github.service import GitExecutionService


logger = logging.getLogger(__name__)


REPOSITORY_ID = 1

GOAL = """
I want to set up Redis in the repository.

Inspect the existing project structure and configuration first.
Determine the appropriate way to add Redis configuration and integration
without unnecessarily changing unrelated parts of the system.
""".strip()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_coding_pipeline():

    logger.info("=" * 100)
    logger.info("Starting Coding Pipeline Integration Test")
    logger.info("=" * 100)

    async for db in get_db():

        # ==============================================================
        # Build pipeline dependencies
        # ==============================================================

        retrieval = RetrievalService(
            db=db,
            client=state.qdrant,
            embedding_model=state.embedding_model,
            model=state.cross_encoder_model,
        )

        planner = PlannerAgent(
            db=db,
            parser=state.code_parser,
            llm=state.llm,
            clone_path="storage\\repositories\\user_123\\sangamesh-g_mediQWIK-version-2.0",
        )

        coding = CodingAgent(
            db=db,
            parser=state.code_parser,
            llm=state.llm,
            clone_path="storage\\repositories\\user_123\\sangamesh-g_mediQWIK-version-2.0",
        )

        executor = ExecutorService(
            db=db,
            parser=state.code_parser,
            clone_path="storage\\repositories\\user_123\\sangamesh-g_mediQWIK-version-2.0",
        )

        git = GitExecutionService()

        nodes = CodingNodes(
            retrieval,
            planner,
            coding,
            executor,
            git,
        )

        pipeline = CodingPipeline(
            nodes=nodes,
            checkpointer=state.checkpointer,
            db=db,
        )

        # ==============================================================
        # Run pipeline
        # ==============================================================

        response = await pipeline.run(
            goal=GOAL,
            repository_id=REPOSITORY_ID,
            repo_url="storage\\repositories\\user_123\\sangamesh-g_mediQWIK-version-2.0",
        )

        # ==============================================================
        # Assertions
        # ==============================================================

        assert response is not None
        assert response.thread_id

        logger.info(
            "Thread ID: %s",
            response.thread_id,
        )

        logger.info(
            "Pipeline status: %s",
            response.status,
        )

        logger.info(
            "response: %s",
            response,
        )

        # Coding pipeline may either:
        #
        #   1. complete
        #   2. stop for human approval
        #
        # Both are valid outcomes for the initial run.

        assert response.status is not None

        logger.info("=" * 100)
        logger.info("Coding Pipeline Integration Test Passed")
        logger.info("=" * 100)

        break
