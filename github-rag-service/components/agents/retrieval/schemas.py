from typing import Literal

from pydantic import BaseModel, Field

from components.retrieval.schemas import RetrievalResponse
from  components.retrieval.schemas import RetrievedContext


class TargetedRetrievalRequest(BaseModel):
    repository_id: int

    chunks: list[str] = Field(default_factory=list)

    symbols: list[str] = Field(default_factory=list)

    top_k: int = 20


class RetrievalDecision(BaseModel):
    """
    Returned by the LLM.
    """

    decision: Literal[
        "retry",
        "complete",
    ]

    remark: str

    retrieval_request: TargetedRetrievalRequest | None = None

    answer: str | None = None


class RetrievalAttempt(BaseModel):
    """
    One complete iteration of the agent.
    """

    iteration: int

    query: str

    retrieval: RetrievalResponse

    decision: RetrievalDecision


class RetrievalAgentState(BaseModel):

    original_question: str

    repository_id: int

    top_k: int

    iteration: int = 0

    max_iterations: int = 3

    accumulated_context: RetrievedContext = Field(
        default_factory=RetrievedContext,
    )

    attempts: list[RetrievalAttempt] = Field(
        default_factory=list,
    )

    final_answer: str | None = None


class RetrievalAgentResponse(BaseModel):

    answer: str

    context: RetrievedContext

    iteration: int