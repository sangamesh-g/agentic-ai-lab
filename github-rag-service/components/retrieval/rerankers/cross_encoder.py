from sentence_transformers import CrossEncoder

from components.retrieval.rerankers.base import (
    BaseReranker,
)

from components.retrieval.schemas import (
    SearchResult,
)


class CrossEncoderReranker(BaseReranker):

    def __init__(
        self,
        model: CrossEncoder,
        batch_size: int = 32,
    ):
        self.model = model
        self.batch_size = batch_size

    async def rerank(
        self,
        query: str,
        results: list[SearchResult],
        top_k: int,
    ) -> list[SearchResult]:

        if not results:
            return []

        #
        # Build query-document pairs.
        #
        pairs = [

            (
                query,
                result.content,
            )

            for result in results

        ]

        #
        # Predict relevance scores.
        #
        scores = self.model.predict(
            pairs,
            batch_size=self.batch_size,
            show_progress_bar=False,
        )

        #
        # Store rerank score.
        #
        for result, score in zip(
            results,
            scores,
        ):

            result.rerank_score = float(
                score
            )

        #
        # Highest relevance first.
        #
        results.sort(
            key=lambda result: result.rerank_score,
            reverse=True,
        )

        return results[:top_k]