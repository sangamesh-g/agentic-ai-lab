from evaluation.evaluators.schemas import ContextAssessment, ContextMetrics


def context_metrics(
    assessment: ContextAssessment, useful_chunks: list[bool], supported_facts: list[bool]
) -> ContextMetrics:
    return ContextMetrics(
        **assessment.model_dump(),
        context_precision=sum(useful_chunks) / len(useful_chunks) if useful_chunks else 0,
        context_recall=sum(supported_facts) / len(supported_facts) if supported_facts else 0,
    )
