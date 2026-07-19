from pydantic import BaseModel, Field


class HybridRAGRequest(BaseModel):

    repository_id: int

    question: str

    top_k: int = Field(
        default=20,
        ge=1,
        le=50,
    )


class HybridRAGResponse(BaseModel):

    answer: str

    response_time: float | None = None

from components.context.schemas import (
    RetrievedContext,
)
from components.retrieval.schemas import (
    SearchResult,
)



class PipelineResult(BaseModel):

    answer: str

    context: RetrievedContext

    retrieval_results: list[SearchResult] | None = None
    # this must need scores with results

    response_time: float | None = None

    retrieval_time: float | None = None

    llm_time: float | None = None