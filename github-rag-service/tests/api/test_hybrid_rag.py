import logging

import pytest

from tests.conftest import question_project_roles

logger = logging.getLogger(__name__)

REQUEST = {
    "repository_id": 1,
    "question": question_project_roles(),
    "top_k": 20,
}


@pytest.mark.integration
@pytest.mark.asyncio
async def test_hybrid_rag_api(client, auth_headers):

    logger.info("=" * 100)
    logger.info("Starting Hybrid API Test")
    logger.info("=" * 100)

    response = await client.post(
        "/rag/hybrid",
        json=REQUEST,
        headers=auth_headers,
    )

    logger.info("Status Code: %s", response.status_code)

    body = response.json()

    assert response.status_code == 200
    assert body is not None
    assert body["answer"]
    assert body["response_time"] > 0

    logger.info("Hybrid API integration test passed.")
