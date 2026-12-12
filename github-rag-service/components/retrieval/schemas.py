from typing import Any

from pydantic import BaseModel, Field, field_validator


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

    def merge(
        self,
        other: "RetrievalScores",
    ) -> None:

        if other.dense is not None:
            self.dense = other.dense

        if other.sparse is not None:
            self.sparse = other.sparse

        if other.symbol is not None:
            self.symbol = other.symbol


class SearchResult(BaseModel):
    """
    Represents a single retrieved chunk produced by any retriever.
    """

    chunk_id: int
    repository_id: int
    document_id: int

    scores: RetrievalScores = Field(default_factory=RetrievalScores)
    # send function rather than calling it.if called function here,it becomes sharable
    # Whenever a new model is created and scores isn't provided, call RetrievalScores() to create a fresh object.
    content: str

    file_path: str
    qualified_name: str | None = None
    chunk_type: str

    start_line: int
    end_line: int

    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("scores", mode="before")
    @classmethod
    def normalize_missing_scores(cls, value: Any) -> Any:
        # Older cached results can contain an explicit null score object.
        return {} if value is None else value

    def debug_string(self) -> str:

        return (
            f"[chunk={self.chunk_id}] "
            f"{self.file_path} "
            f"{self.start_line}-{self.end_line} | "
            f"dense={self.scores.dense} "
            f"sparse={self.scores.sparse} "
            f"symbol={self.scores.symbol} "
            f"rrf={self.scores.rrf} "
            f"rerank={self.scores.rerank}"
        )


class RetrievalRequest(BaseModel):
    """
    Request passed into a retriever.
    """

    query: str

    repository_id: int

    top_k: int = 20


from components.context.schemas import RetrievedContext


class RetrievalResponse(BaseModel):
    retrieved_chunk_texts: list[str] | None = None
    retrieved_chunk_ids: list[int] | None = None
    reranked_chunk_ids: list[int] | None = None
    context: RetrievedContext
    results: list[SearchResult] | None = None
