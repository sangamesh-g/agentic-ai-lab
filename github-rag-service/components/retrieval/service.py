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
from components.retrieval.schemas import RetrievalResponse
from core.state import state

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
    ) -> RetrievalResponse:
        """
        Retrieval Pipeline

        Hybrid Retrieval
                ↓
        Cross Encoder
                ↓
        Context Builder
        """

        cached = await state.cache.get_retrieval(
            repository_id=request.repository_id,
            query=request.query,
            top_k=request.top_k,
            model=RetrievalResponse,
        )

        if cached is not None:
            return cached

        retrieval_results = await self.retriever.retrieve(
            request,
        )

        reranked_results = await self.reranker.rerank(
            query=request.query,
            results=retrieval_results,
            top_k=request.top_k,
        )

        expanded_results = await self.context_expander.expand(
            reranked_results,
        )

        context = self.context_builder.build(
            expanded_results,
        )

        response = RetrievalResponse(
            context=context,
            results=expanded_results,
        )

        await state.cache.set_retrieval(
            repository_id=request.repository_id,
            query=request.query,
            top_k=request.top_k,
            value=response,
        )

        return response