from pydantic import BaseModel, Field

from evaluation.evaluators.schemas import AnswerAssessment, AnswerMetrics


class ClaimVerdict(BaseModel):
    claim: str = Field(
        description="One distinct, independently checkable statement from the generated answer."
    )
    supported: bool = Field(
        description=(
            "Using only final_context, does the evidence support this claim? "
            "Return true if the context states or clearly implies the claim. "
            "Return false if the context is silent, ambiguous, or contradicts the claim. "
            "Evaluate support independently of whether the reference says the claim is correct."
        )
    )
    correct: bool | None = Field(
        description=(
            "Using only the ground-truth reference, is this claim accurate? "
            "Return true if the reference confirms the claim, false if it contradicts the claim, "
            "and null if it gives too little information to decide. "
            "Use the same rule whether supported is true or false."
        )
    )


def evaluate_answer(
    assessment: AnswerAssessment, claims: list[ClaimVerdict]
) -> AnswerMetrics:
    """Combine the judge's answer ratings with fractions calculated from its claim verdicts."""
    total_claims = len(claims)
    supported_claims = sum(claim.supported for claim in claims)
    unsupported_claims = total_claims - supported_claims

    # An unverifiable claim still counts for context support, but has no correctness verdict.
    correctness_verdicts = [
        claim.correct for claim in claims if claim.correct is not None
    ]
    verifiable_claims = len(correctness_verdicts)
    correct_claims = correctness_verdicts.count(True)

    return AnswerMetrics(
        **assessment.model_dump(),
        faithfulness=supported_claims / total_claims if total_claims else None,
        hallucination_rate=unsupported_claims / total_claims if total_claims else None,
        factual_correctness=correct_claims / verifiable_claims
        if verifiable_claims
        else None,
    )
