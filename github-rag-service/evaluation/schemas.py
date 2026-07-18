from pydantic import BaseModel


from pipelines.schemas import PipelineResult

class EvaluationRequest(BaseModel):

    question: str

    ground_truth: str

    pipeline_result: PipelineResult

