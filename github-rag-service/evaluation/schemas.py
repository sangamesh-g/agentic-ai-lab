from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from evaluation.evaluators.schemas import EvaluationMetrics
from pipelines.hybrid.schemas import PipelineResult


class EvaluationRequest(BaseModel):
    evaluation_id: UUID = Field(
        default_factory=uuid4,
        description="Identifier for this evaluation, generated when omitted.",
    )
    repository_id: int
    question: str
    ground_truth: str
    top_k: int = Field(default=10, gt=0)
    relevant_chunk_ids: set[int] | None = Field(
        default=None,
        description="Optional relevance labels for manual ranking metrics. Ragas scores the retrieved text.",
    )


class EvaluationResponse(BaseModel):
    evaluation_id: UUID = Field(
        description="Identifier shared by the evaluation request and its metrics log entry."
    )
    pipeline_result: PipelineResult
    metrics: EvaluationMetrics


class RagasMetrics(BaseModel):
    """Native Ragas scores. Missing inputs and undefined statistics yield null."""

    context_precision: float | None
    context_recall: float | None
    context_relevance: float | None
    faithfulness: float | None
    response_groundedness: float | None
    answer_relevancy: float | None
    answer_accuracy: float | None
    answer_correctness: float | None
    factual_correctness: float | None
    noise_sensitivity: float | None


class RagasEvaluationResponse(BaseModel):
    evaluation_id: UUID
    model: str
    pipeline_result: PipelineResult
    metrics: RagasMetrics
