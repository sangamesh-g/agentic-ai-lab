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

    def _deduplicate(
        self,
        ranking: list[SearchResult],
    ) -> list[SearchResult]:
        """
        Remove duplicate chunk_ids produced by a single retriever.

        If duplicates exist, keep the one having the highest
        retrieval score (dense/sparse/symbol).
        """

        unique: dict[int, SearchResult] = {}

        for result in ranking:

            existing = unique.get(
                result.chunk_id
            )

            if existing is None:

                unique[result.chunk_id] = result

                continue

            #
            # Keep the higher individual retrieval score.
            #
            existing_score = max(
                filter(
                    lambda x: x is not None,
                    [
                        existing.scores.dense,
                        existing.scores.sparse,
                        existing.scores.symbol,
                    ],
                ),
                default=float("-inf"),
            )

            current_score = max(
                filter(
                    lambda x: x is not None,
                    [
                        result.scores.dense,
                        result.scores.sparse,
                        result.scores.symbol,
                    ],
                ),
                default=float("-inf"),
            )

            if current_score > existing_score:

                unique[result.chunk_id] = result

        return list(unique.values())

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

        if top_k is not None:

            return fused[:top_k]

        return fused