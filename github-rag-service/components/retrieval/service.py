from components.context.builder import ContextBuilder
from components.context.schemas import RetrievedContext

from components.retrieval.rerankers.cross_encoder import CrossEncoderReranker
from components.retrieval.retrievers.hybrid import HybridRetriever
from components.retrieval.schemas import RetrievalRequest
from sqlalchemy.ext.asyncio import AsyncSession
from sentence_transformers import CrossEncoder,SentenceTransformer
from qdrant_client import QdrantClient
from utils.measure import measure_time
from components.context.expander import ContextExpander

class RetrievalService:

    def __init__(
        self,
        db: AsyncSession,
        client: QdrantClient,
        embedding_model: SentenceTransformer,
        model: CrossEncoder,
    ):

        self.retriever = HybridRetriever(db,client,embedding_model)
        self.reranker = CrossEncoderReranker(model)
        self.context_builder = ContextBuilder()
        self.context_expander = ContextExpander(db)

    @measure_time("RetrievalService.retrieve")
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

        results = await self.context_expander.expand(
            results,
        )

        return self.context_builder.build(
            results,
        )