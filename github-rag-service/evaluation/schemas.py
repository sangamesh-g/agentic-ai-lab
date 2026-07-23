from pydantic import BaseModel

from evaluation.evaluators.schemas import EvaluationMetrics
from pipelines.hybrid.schemas import PipelineResult

class EvaluationRequest(BaseModel):

    repository_id: int

    question: str

    ground_truth: str

    top_k: int = 10


class EvaluationResponse(BaseModel):

    pipeline_result: PipelineResult

    metrics: EvaluationMetrics