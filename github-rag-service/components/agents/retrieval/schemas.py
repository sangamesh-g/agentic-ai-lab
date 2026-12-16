from components.retrieval.schemas import RetrievedContext
from pydantic import BaseModel, Field


class RetrievalAgentState(BaseModel):
    question: str

    repository_id: int

    top_k: int

    accumulated_context: RetrievedContext = Field(
        default_factory=RetrievedContext,
    )

    iteration: int = 0

    max_iterations: int = 3


class RetrievalAgentResponse(BaseModel):
    answer: str

    context: RetrievedContext

    iteration: int
