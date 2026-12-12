from math import log2

from evaluation.evaluators.schemas import RetrievalMetrics


def relevant_ranks(chunk_ids: list[int], relevant: set[int], k: int) -> list[int]:
    if k < 1:
        raise ValueError("top_k must be positive")
    remaining = relevant.copy()
    ranks = []
    for rank, chunk_id in enumerate(chunk_ids[:k], start=1):
        if chunk_id in remaining:
            ranks.append(rank)
            remaining.remove(chunk_id)
    return ranks


def retrieval_metrics(ranks: list[int], relevant_count: int, k: int) -> RetrievalMetrics:
    gain = sum(1 / log2(rank + 1) for rank in ranks)
    ideal = sum(1 / log2(rank + 1) for rank in range(1, min(k, relevant_count) + 1))
    return RetrievalMetrics(
        precision_at_k=len(ranks) / k,
        recall_at_k=len(ranks) / relevant_count if relevant_count else 0,
        mrr=1 / ranks[0] if ranks else 0,
        ndcg=gain / ideal if ideal else 0,
    )
