from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from evaluation.evaluators.schemas import EvaluationMetrics
from pipelines.hybrid.schemas import PipelineResult


class EvaluationRequest(BaseModel):
    evaluation_id: UUID = Field(default_factory=uuid4, description="Identifier for this evaluation, generated when omitted.")
    repository_id: int
    question: str
    ground_truth: str
    top_k: int = Field(default=10, gt=0)
    relevant_chunk_ids: set[int] | None = Field(
        default=None,
        description="All known relevant chunk IDs, including misses. Omit to judge relevance within the candidate pool.",
    )


class EvaluationResponse(BaseModel):
    evaluation_id: UUID = Field(description="Identifier shared by the evaluation request and its metrics log entry.")
    pipeline_result: PipelineResult
    metrics: EvaluationMetrics
