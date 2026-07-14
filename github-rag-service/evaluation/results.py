from pydantic import BaseModel

from evaluation.dataset.schemas import (
    EvaluationSample,
)


class EvaluationResult(BaseModel):

    sample: EvaluationSample

    answer: str

    retrieved_context: list[str]

    latency_seconds: float