import logging
from unittest.mock import AsyncMock, MagicMock

import pytest


logging.basicConfig(level=logging.INFO)


@pytest.fixture
def mock_db():
    return AsyncMock()


@pytest.fixture
def mock_llm():

    llm = MagicMock()

    llm.generate = AsyncMock(
        return_value="MongoDB stores data as BSON documents."
    )

    return llm


@pytest.fixture
def mock_embedding_model():
    return MagicMock()


@pytest.fixture
def mock_cross_encoder():
    return MagicMock()


@pytest.fixture
def mock_qdrant():
    return MagicMock()


@pytest.fixture
def logger():
    return logging.getLogger("tests")