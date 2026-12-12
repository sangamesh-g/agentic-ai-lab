from qdrant_client import QdrantClient
from sentence_transformers import (
    CrossEncoder,
    SentenceTransformer,
)
from sqlalchemy.ext.asyncio import (
    AsyncSession,
)

from components.context.builder import ContextBuilder
from components.context.expander import ContextExpander
from components.retrieval.rerankers.cross_encoder import (
    CrossEncoderReranker,
)
from components.retrieval.retrievers.hybrid import (
    HybridRetriever,
)
from components.retrieval.schemas import (
    RetrievalRequest,
    RetrievalResponse,
)
from core.state import state
from db.session import get_session_factory
from utils.measure import measure_time


class RetrievalService:
    def __init__(
        self,
        db: AsyncSession,
        client: QdrantClient,
        embedding_model: SentenceTransformer,
        model: CrossEncoder,
    ):

        self.retriever = HybridRetriever(
            session_factory=get_session_factory(),
            client=client,
            embedding_model=embedding_model,
        )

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
        Context Expansion
                ↓
        Context Builder
        """

        cached = await state.cache.get_retrieval(
            repository_id=request.repository_id,
            query=request.query,
            top_k=request.top_k,
            model=RetrievalResponse,
        )

        if (
            cached is not None
            and cached.retrieved_chunk_ids is not None
            and cached.retrieved_chunk_texts is not None
            and len(cached.retrieved_chunk_ids) == len(cached.retrieved_chunk_texts)
            and cached.results is not None
            and cached.reranked_chunk_ids is not None
        ):
            return cached

        retrieval_results = await self.retriever.retrieve(
            request,
        )

        retrieved_ids = [result.chunk_id for result in retrieval_results]
        retrieved_texts = [result.content for result in retrieval_results]
        reranked_results = await self.reranker.rerank(
            query=request.query,
            results=retrieval_results,
            top_k=request.top_k,
        )

        reranked_ids = [result.chunk_id for result in reranked_results]
        expanded_results = await self.context_expander.expand(
            reranked_results,
        )

        context = self.context_builder.build(
            expanded_results,
        )

        response = RetrievalResponse(
            retrieved_chunk_ids=retrieved_ids,
            retrieved_chunk_texts=retrieved_texts,
            reranked_chunk_ids=reranked_ids,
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
