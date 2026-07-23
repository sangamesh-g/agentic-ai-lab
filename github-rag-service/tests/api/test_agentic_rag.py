import json
import logging

import pytest
from fastapi.testclient import TestClient

from main import app

logger = logging.getLogger(__name__)


REQUEST = {
    "repository_id": 1,
    "question": (
        "tell me all the roles in the project, "
        "how universities, ambassadors are created/registered "
        "and also who manages all these things. "
        "Who can create university? "
        "How many people can be there in one university "
        "(like ambassadors, leads etc are there)"
    ),
    "top_k": 20,
    "max_iterations": 2,
}


@pytest.mark.integration
def test_agentic_rag():

    logger.info("=" * 100)
    logger.info("Starting Agentic RAG Integration Test")
    logger.info("=" * 100)

    with TestClient(app) as client:# synchronous client

        logger.info("Sending Request")
        logger.info(json.dumps(REQUEST, indent=2))

        response = client.post(
            "/rag/agentic",
            json=REQUEST,
        )

        logger.info("-" * 100)
        logger.info("Status Code : %s", response.status_code)

        try:
            body = response.json()

            logger.info("Response JSON")
            logger.info(json.dumps(body, indent=2))

        except Exception:
            logger.exception("Unable to parse response")
            body = None

        logger.info("=" * 100)

        assert response.status_code == 200

        assert body is not None

        assert body["answer"]

        assert body["context"]

        assert body["iteration"] <= REQUEST["max_iterations"]

        logger.info("Integration Test Passed")