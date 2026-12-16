from evaluation.evaluators.schemas import RerankingMetrics
from evaluation.ranking import RankingAtK


def evaluate_reranking(
    reranked_chunk_ids: list[int], relevant_chunk_ids: set[int], top_k: int
) -> RerankingMetrics:
    """Score the order produced by the cross-encoder, before context expansion."""
    reranked_order = RankingAtK.from_chunk_ids(
        reranked_chunk_ids, relevant_chunk_ids, top_k
    )

    # AP rewards finding multiple relevant chunks early. MAP averages AP across questions.
    sum_of_precision_at_hits = 0.0
    for hits_so_far, position in enumerate(reranked_order.relevant_positions, start=1):
        sum_of_precision_at_hits += hits_so_far / position

    possible_hits = min(top_k, len(relevant_chunk_ids))
    average_precision = (
        sum_of_precision_at_hits / possible_hits if possible_hits else 0.0
    )
    return RerankingMetrics(
        precision_at_k=reranked_order.precision(),
        recall_at_k=reranked_order.recall(),
        mrr=reranked_order.reciprocal_rank(),
        ndcg=reranked_order.normalized_discounted_gain(),
        map=average_precision,
        hit_rate_at_k=float(bool(reranked_order.relevant_positions)),
    )
