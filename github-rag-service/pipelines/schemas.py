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

class AgenticRAGRequest(BaseModel):

    repository_id: int

    question: str

    top_k: int = Field(
        default=20,
        ge=1,
        le=50,
    )

    max_iterations: int = Field(
        default=2,
        ge=1,
        le=10,
    )

class AgenticRAGResponse(BaseModel):

    answer: str

    response_time: float | None = None

    iteration: int | None = None