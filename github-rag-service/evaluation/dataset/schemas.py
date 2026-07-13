from pydantic import BaseModel, Field


class EvaluationSample(BaseModel):

    id: int

    repository: str

    question: str

    reference_answer: str

    reference_chunks: list[str] = Field(
        default_factory=list,
    )

    reference_symbols: list[str] = Field(
        default_factory=list,
    )

    expected_files: list[str] = Field(
        default_factory=list,
    )

    difficulty: str

    category: str

    reasoning_type: str

    requires_multi_hop: bool = False

    notes: str | None = None