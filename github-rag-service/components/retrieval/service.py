from components.context.builder import ContextBuilder
from components.context.schemas import RetrievedContext

from components.retrieval.rerankers.base import BaseReranker
from components.retrieval.retrievers.base import BaseRetriever
from components.retrieval.schemas import RetrievalRequest


class RetrievalService:

    def __init__(
        self,
        retriever: BaseRetriever,
        reranker: BaseReranker,
        context_builder: ContextBuilder,
    ):

        self.retriever = retriever
        self.reranker = reranker
        self.context_builder = context_builder

    async def retrieve(
        self,
        request: RetrievalRequest,
    ) -> RetrievedContext:
        """
        Retrieval Pipeline

        Hybrid Retrieval
                ↓
        Cross Encoder
                ↓
        Context Builder
        """

        results = await self.retriever.retrieve(
            request,
        )

        results = await self.reranker.rerank(
            query=request.query,
            results=results,
            top_k=request.top_k,
        )

        return self.context_builder.build(
            results,
        )