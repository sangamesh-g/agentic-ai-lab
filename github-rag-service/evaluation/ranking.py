"""Binary relevance formulas shared by the two stages that produce ordered chunk IDs."""

from dataclasses import dataclass
from itertools import islice
from math import log2


@dataclass
class RankingAtK:
    top_k: int
    total_relevant_chunks: int
    relevant_positions: list[int]

    @classmethod
    def from_chunk_ids(
        cls, ordered_chunk_ids: list[int], relevant_chunk_ids: set[int], top_k: int
    ) -> "RankingAtK":
        """If only B is relevant, [A, B, B] has one relevant position: [2]."""
        if top_k < 1:
            raise ValueError("top_k must be positive")
        counted_chunk_ids = set()
        relevant_positions = []
        for position, chunk_id in enumerate(islice(ordered_chunk_ids, top_k), start=1):
            if chunk_id in relevant_chunk_ids and chunk_id not in counted_chunk_ids:
                relevant_positions.append(position)
                counted_chunk_ids.add(chunk_id)
        return cls(top_k, len(relevant_chunk_ids), relevant_positions)

    def precision(self) -> float:
        return len(self.relevant_positions) / self.top_k

    def recall(self) -> float:
        if self.total_relevant_chunks == 0:
            return 0.0
        return len(self.relevant_positions) / self.total_relevant_chunks

    def reciprocal_rank(self) -> float:
        if not self.relevant_positions:
            return 0.0
        return 1 / self.relevant_positions[0]

    def normalized_discounted_gain(self) -> float:
        if not self.relevant_positions:
            return 0.0
        best_possible_hits = min(self.top_k, self.total_relevant_chunks)
        ideal_positions = range(1, best_possible_hits + 1)
        actual_gain = sum(
            1 / log2(position + 1) for position in self.relevant_positions
        )
        ideal_gain = sum(1 / log2(position + 1) for position in ideal_positions)
        return actual_gain / ideal_gain
