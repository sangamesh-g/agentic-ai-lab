from pydantic import BaseModel, Field

from evaluation.evaluators.schemas import AnswerAssessment, AnswerMetrics


class ClaimVerdict(BaseModel):
    claim: str
    supported: bool = Field(description="The final context supports this factual claim.")
    correct: bool | None = Field(description="True or false if verifiable against the reference and evidence, otherwise null.")


def answer_metrics(assessment: AnswerAssessment, claims: list[ClaimVerdict]) -> AnswerMetrics:
    verified = [claim.correct for claim in claims if claim.correct is not None]
    supported = sum(claim.supported for claim in claims)
    return AnswerMetrics(
        **assessment.model_dump(),
        faithfulness=supported / len(claims) if claims else None,
        hallucination_rate=(len(claims) - supported) / len(claims) if claims else None,
        factual_correctness=sum(verified) / len(verified) if verified else None,
    )
