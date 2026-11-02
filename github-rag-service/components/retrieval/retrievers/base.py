from abc import ABC, abstractmethod

from components.retrieval.schemas import (
    RetrievalRequest,
    SearchResult,
)


class BaseRetriever(ABC):
    """
    Base interface for every retriever.
    """

    @abstractmethod
    def retrieve(
        self,
        request: RetrievalRequest,
    ) -> list[SearchResult]:
        """
        Retrieve the most relevant chunks.
        """
        raise NotImplementedError
