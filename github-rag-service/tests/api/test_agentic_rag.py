import logging
import time

import pytest

from tests.conftest import question_project_roles

logger = logging.getLogger(__name__)

REQUEST = {
    "repository_id": 1,
    "question": question_project_roles(),
    "top_k": 20,
    "max_iterations": 2,
}


@pytest.mark.integration
@pytest.mark.asyncio
async def test_agentic_rag(client, auth_headers):

    logger.info("=" * 100)
    logger.info("Starting Agentic RAG API Test")
    logger.info("=" * 100)

    start_time = time.perf_counter()

    response = await client.post(
        "/rag/agentic",
        json=REQUEST,
        headers=auth_headers,
    )

    logger.info("Response Time: %s seconds", time.perf_counter() - start_time)

    logger.info("Status Code: %s", response.status_code)

    body = response.json()
    # logger.info("Response Body:\n %s", body)

    assert response.status_code == 200
    assert body is not None
    assert body["answer"]
    assert body["iteration"] <= REQUEST["max_iterations"]

    logger.info("Response Time: %s", body["response_time"])
    logger.info("Agentic API integration test passed.")
