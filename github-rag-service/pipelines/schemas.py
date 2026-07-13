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