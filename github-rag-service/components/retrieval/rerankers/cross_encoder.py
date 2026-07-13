from sentence_transformers import CrossEncoder

from components.retrieval.rerankers.base import (
    BaseReranker,
)

from components.retrieval.schemas import (
    SearchResult,
)
from utils.measure import measure_time

class CrossEncoderReranker(BaseReranker):

    def __init__(
        self,
        model: CrossEncoder,
        batch_size: int = 32,
    ):
        self.model = model
        self.batch_size = batch_size

    
    @measure_time("CrossEncoderReranker.rerank")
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

            result.scores.rerank = float(
                score
            )

        #
        # Highest relevance first.
        #
        results.sort(
            key=lambda result: result.scores.rerank or float("-inf"),# if result.scores.rerank is None only then  it become -inf(the least real number)
            reverse=True,
        )

        print("\nCross Encoder Ranking")

        for rank, result in enumerate(results[:top_k], 1):

            print(

                f"{rank:2d}. "

                f"{result.file_path} "

                f"{result.qualified_name} "

                f"RRF={result.scores.rrf:.4f} "

                f"Rerank={result.scores.rerank:.4f}"

            )

        return results[:top_k]