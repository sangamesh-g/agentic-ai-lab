from pydantic import BaseModel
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

    iteration: int | None = None