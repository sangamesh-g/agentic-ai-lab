import json
import logging

import pytest
from fastapi.testclient import TestClient

from main import app

logger = logging.getLogger(__name__)

ACCESS_TOKEN = "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyXzEyMyIsInVzZXJuYW1lIjoic2FuZ3UiLCJlbWFpbCI6InNhbmd1QGV4YW1wbGUuY29tIiwicm9sZSI6ImFkbWluIiwiZXhwIjoxNzg3NDc5NjIzfQ.gQ7d0UFJHXx9mCAsvV2TK1FCm5TTTJwb-IJFWjJTlMO5oxfkKV24hAdiY_R5B525t8lmHwUQRwJ8Uv-O1bZxqOyVE4VYbCI6WJ5RKrHPdA__uMnDKBBIC69zTFxUu3-QR-IU-uoTIGCDCrRlF1GcM1CnFgVGt10iSD3Ck6R2KXCioUTFxcMCErrgotBebR_xyICizcYwuGy9tG_Ituim-zExQwMZpvPKRkhM6m86rxnefo6XVAJQfvpoOGUsOGwegW5TqGnYCuuKr1uDaJ4cbs8mRBCcz46b7FHD8jB2arQCaWuKJRZ7tXO-fhFLGCfpgr1PTOZ2xRaLXgk_O5IXljIRL_L-IyXM7TIwLNUKykdPruN2lLD-fmsm7p__86Uzsp_v-jKRPw8ox5bGqe5czXku_2QGxUzPeLsVCNVOTekFZmHTLo9s5VU6FHW9ObE-oppdV36xfcMipV4sLZvkYzfPLH5I7DLwgh3zZEowdvtRxzKU3LezDfdE9VPxAMJdrsX4wIZFlO7SDmkHoAK9OrSjb7ULteW8NmZFuWO3vTKDjfbqnbH3YidKvGy1M6mm2rlt72Tw8c_YYLiY4zUvTXREr13N3UZZt7EIgblPmnfQNOKBLcGPdmDRtnN1YN8X4LwTJ35cXvtY6jRirt28jyUhebz6GdGVTFR5MmJlE4Q"

REQUEST = {
    "repository_id": 1,
    "question": (
        "tell me all the roles in the project, "
        "how universities, ambassadors are created/registered "
        "and who manages them"
    ),
    "top_k": 20,
}


@pytest.mark.integration
def test_hybrid_rag_api():

    logger.info("=" * 100)
    logger.info("Starting Hybrid RAG API Integration Test")
    logger.info("=" * 100)

    with TestClient(app) as client:

        logger.info("Request")
        logger.info(json.dumps(REQUEST, indent=2))

        response = client.post(
            "/rag/hybrid",
            json=REQUEST,
            headers={
                "Authorization": f"Bearer {ACCESS_TOKEN}"
            },
        )

        logger.info("-" * 100)
        logger.info("Status Code: %s", response.status_code)

        try:
            body = response.json()

            logger.info("Response")
            logger.info(json.dumps(body, indent=2))

        except Exception:
            logger.exception("Unable to parse response")
            body = None

        assert response.status_code == 200
        assert body is not None
        assert body["answer"]
        assert body["context"]
        assert body["response_time"] > 0

        logger.info("Hybrid API integration test passed.")