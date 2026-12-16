from evaluation.evaluators.schemas import RetrievalMetrics
from evaluation.ranking import RankingAtK


def evaluate_retrieval(
    retrieved_chunk_ids: list[int], relevant_chunk_ids: set[int], top_k: int
) -> RetrievalMetrics:
    """Score the hybrid retriever's original order, before cross-encoder reranking."""
    retrieval_order = RankingAtK.from_chunk_ids(
        retrieved_chunk_ids, relevant_chunk_ids, top_k
    )
    return RetrievalMetrics(
        precision_at_k=retrieval_order.precision(),
        recall_at_k=retrieval_order.recall(),
        mrr=retrieval_order.reciprocal_rank(),
        ndcg=retrieval_order.normalized_discounted_gain(),
    )
