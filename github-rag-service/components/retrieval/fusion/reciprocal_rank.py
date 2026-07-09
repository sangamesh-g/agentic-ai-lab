from collections import defaultdict

from components.retrieval.schemas import SearchResult
from utils.measure import measure_time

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

    @measure_time("ReciprocalRankFusion.fuse")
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

                existing = results.get(
                    result.chunk_id
                )

                if existing is None:

                    results[result.chunk_id] = result

                else:

                    existing.scores.merge(
                        result.scores
                    )

        for result in results.values():

            result.scores.rrf = scores[
                result.chunk_id
            ]

        fused = sorted(
            results.values(),
            key=lambda result: result.scores.rrf,
            reverse=True,
        )

        return (
            fused[:top_k]
            if top_k is not None
            else fused
        )