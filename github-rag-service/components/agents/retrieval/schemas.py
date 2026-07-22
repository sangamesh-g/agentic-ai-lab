from typing import Literal

from pydantic import BaseModel, Field

from components.context.schemas import RetrievedContext


class RetrievalAttempt(BaseModel):

    iteration: int

    query: str

    context: RetrievedContext

    decision: Literal[
        "retry",
        "complete",
    ]

    reason: str

    answer: str | None = None


class RetrievalAgentState(BaseModel):

    original_question: str

    current_query: str

    repository_id: int

    top_k: int

    iteration: int = 0

    max_iterations: int = 3

    attempts: list[RetrievalAttempt] = Field(
        default_factory=list,
    )

    final_answer: str | None = None


class RetrievalDecision(BaseModel):

    decision: Literal[
        "retry",
        "complete",
    ]

    reason: str

    query: str | None = None

    answer: str | None = None