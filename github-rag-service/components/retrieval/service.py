from components.context.builder import ContextBuilder
from components.context.schemas import RetrievedContext

from components.retrieval.rerankers.cross_encoder import CrossEncoderReranker
from components.retrieval.retrievers.hybrid import HybridRetriever
from components.retrieval.schemas import RetrievalRequest
from sqlalchemy.ext.asyncio import AsyncSession
from core.models.cross_encoder import CrossEncoder

class RetrievalService:

    def __init__(
        self,
        db: AsyncSession,
        model: CrossEncoder,
    ):

        self.retriever = HybridRetriever(db)
        self.reranker = CrossEncoderReranker(model)
        self.context_builder = ContextBuilder()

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