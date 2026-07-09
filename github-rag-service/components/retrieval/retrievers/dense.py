from domain.chunks.repository import ChunkRepository
from domain.embeddings.service import EmbeddingService

from components.retrieval.retrievers.base import BaseRetriever
from components.retrieval.schemas import (
    RetrievalRequest,
    SearchResult,
    RetrievalScores,
)
from sqlalchemy.ext.asyncio import AsyncSession
from qdrant_client import QdrantClient 
from sentence_transformers import SentenceTransformer
from utils.measure import measure_time

class DenseRetriever(BaseRetriever):

    def __init__(
        self,
        db: AsyncSession,
        client: QdrantClient,
        embedding_model: SentenceTransformer,
    ):

        self.embedding_service = EmbeddingService(db, client, embedding_model)
        self.chunk_repository = ChunkRepository(db)

    @measure_time("DenseRetriever.retrieve")
    async def retrieve(
        self,
        request: RetrievalRequest,
    ) -> list[SearchResult]:

        results: list[SearchResult] = []

        #
        # Search every repository independently.
        #
        for repository_id in request.repository_ids:

            hits = await self.embedding_service.search(
                repository_id=repository_id,
                query=request.query,
                limit=request.top_k,
            )

            if not hits:
                continue

            contents = (
                await self.chunk_repository
                .get_chunk_contents(
                    [hit['chunk_id'] for hit in hits]
                )
            )

            for hit in hits:

                content = contents.get(hit['chunk_id'])

                if content is None:
                    continue

                results.append(

                    SearchResult(

                        chunk_id=hit['chunk_id'],

                        repository_id=hit['repository_id'],

                        document_id=hit['document_id'],

                        scores=RetrievalScores(dense=float(hit['score'])),

                        content=content,

                        file_path=hit['file_path'],

                        qualified_name=hit['qualified_name'],

                        chunk_type=hit['chunk_type'],

                        start_line=hit['start_line'],

                        end_line=hit['end_line'],

                    )

                )

        #
        # If multiple repositories are searched,
        # keep only the global top-k.
        #
        results.sort(
            key=lambda result: result.scores.dense,
            reverse=True,
        )

        return results[: request.top_k]