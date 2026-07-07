from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

class RetrievalScores(BaseModel):

    #
    # Individual retrievers
    #
    dense: float | None = None

    sparse: float | None = None

    symbol: float | None = None

    #
    # Fusion
    #
    rrf: float | None = None

    #
    # Cross Encoder
    #
    rerank: float | None = None


class SearchResult(BaseModel):
    """
    Represents a single retrieved chunk produced by any retriever.
    """

    chunk_id: int
    repository_id: int
    document_id: int

    scores: RetrievalScores = RetrievalScores()

    content: str

    file_path: str
    qualified_name: str | None = None
    chunk_type: str

    start_line: int
    end_line: int

    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievalRequest(BaseModel):
    """
    Request passed into a retriever.
    """

    query: str

    repository_ids: list[int]

    top_k: int = 20


class RetrievalResponse(BaseModel):
    """
    Final output returned by RetrievalService.
    """

    query: str

    results: list[SearchResult]

    elapsed_ms: float