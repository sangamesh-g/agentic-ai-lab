from evaluation.evaluators.retrieval import retrieval_metrics
from evaluation.evaluators.schemas import RerankingMetrics


def reranking_metrics(ranks: list[int], relevant_count: int, k: int) -> RerankingMetrics:
    base = retrieval_metrics(ranks, relevant_count, k)
    precision_sum = sum(hits / rank for hits, rank in enumerate(ranks, start=1))
    return RerankingMetrics(
        **base.model_dump(),
        map=precision_sum / min(relevant_count, k) if relevant_count else 0,
        hit_rate_at_k=float(bool(ranks)),
    )
