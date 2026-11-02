# 1. Cross Encoder
# 2. LLM Reranker
# 3. Rule-based Reranking
# 4. Metadata Reranking
# 5. Graph-based Reranking
# 6. Feedback-based Reranking
# 7. Hybrid Reranking

from abc import ABC, abstractmethod

from components.retrieval.schemas import SearchResult


class BaseReranker(ABC):
    @abstractmethod
    async def rerank(
        self,
        query: str,
        results: list[SearchResult],
        top_k: int,
    ) -> list[SearchResult]:
        """
        Rerank retrieved search results.
        """
        raise NotImplementedError
