from evaluation.evaluators.schemas import ContextAssessment, ContextMetrics


def evaluate_context(
    assessment: ContextAssessment,
    useful_context_chunks: list[bool],
    supported_reference_facts: list[bool],
) -> ContextMetrics:
    """Score the evidence actually shown to the answer model. Each True is one judge-confirmed hit."""
    chunk_count = len(useful_context_chunks)
    reference_fact_count = len(supported_reference_facts)
    return ContextMetrics(
        **assessment.model_dump(),
        context_precision=useful_context_chunks.count(True) / chunk_count
        if chunk_count
        else 0.0,
        context_recall=supported_reference_facts.count(True) / reference_fact_count
        if reference_fact_count
        else 0.0,
    )
