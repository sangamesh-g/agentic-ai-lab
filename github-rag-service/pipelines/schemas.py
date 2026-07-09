from pydantic import BaseModel, Field


class HybridRAGRequest(BaseModel):

    repository_ids: list[int] = Field(
        min_length=1,
    )

    question: str

    top_k: int = Field(
        default=10,
        ge=1,
        le=50,
    )


class HybridRAGResponse(BaseModel):

    answer: str