from abc import ABC, abstractmethod

from components.retrieval.schemas import SearchResult


class BaseExpander(ABC):

    @abstractmethod
    async def expand(
        self,
        results: list[SearchResult],
    ) -> list[SearchResult]:
        """
        Expand retrieved search results with additional context.
        """
        raise NotImplementedError