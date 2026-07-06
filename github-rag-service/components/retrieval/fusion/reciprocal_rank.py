from collections import defaultdict

from components.retrieval.schemas import SearchResult


class ReciprocalRankFusion:
    """
    Reciprocal Rank Fusion (RRF).

    Combines multiple(sparse,dense,symbol) ranked retrieval results into a single ranking.

    Paper:
        Reciprocal Rank Fusion Outperforms Condorcet and
        Individual Rank Learning Methods.
    """

    def __init__(
        self,
        k: int = 60,
    ):
        self.k = k

    def fuse(
        self,
        *rankings: list[SearchResult],
        top_k: int | None = None,
    ) -> list[SearchResult]:
        """
        Fuse multiple ranked result lists.

        Parameters
        ----------
        rankings:
            Multiple ranked SearchResult lists.

        Returns
        -------
        list[SearchResult]
            Fused ranking sorted by RRF score.
        """

        #
        # chunk_id -> accumulated RRF score
        #
        scores: dict[int, float] = defaultdict(float)

        #
        # chunk_id -> SearchResult
        #
        results: dict[int, SearchResult] = {}

        for ranking in rankings:

            for rank, result in enumerate(
                ranking,
                start=1,
            ):

                scores[result.chunk_id] += (
                    1.0 / (self.k + rank)
                )

                #
                # Keep the first SearchResult.
                # All retrievers should return the same
                # metadata for the same chunk.
                #
                results.setdefault(
                    result.chunk_id,
                    result,
                )

        fused = sorted(

            results.values(),

            key=lambda result: (
                scores[result.chunk_id]
            ),

            reverse=True,

        )

        if top_k is not None:
            fused = fused[:top_k]

        #
        # Replace retriever score with fused score.
        #
        for result in fused:

            result.score = scores[
                result.chunk_id
            ]

        return fused