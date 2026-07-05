from domain.chunks.repository import ChunkRepository
from domain.embeddings.service import EmbeddingService

from components.retrieval.retrievers.base import BaseRetriever
from components.retrieval.schemas import (
    RetrievalRequest,
    SearchResult,
    RetrieverType,
)
from sqlalchemy.ext.asyncio import AsyncSession
from qdrant_client import QdrantClient 
from sentence_transformers import SentenceTransformer


class DenseRetriever(BaseRetriever):

    def __init__(
        self,
        db: AsyncSession,
        client: QdrantClient,
        embedding_model: SentenceTransformer,
    ):

        self.embedding_service = EmbeddingService(db, client, embedding_model)
        self.chunk_repository = ChunkRepository(db)

    async def retrieve(
        self,
        request: RetrievalRequest,
    ) -> list[SearchResult]:

        results: list[SearchResult] = []

        #
        # Search every repository independently.
        #
        for repository_id in request.repository_ids:

            points = await self.embedding_service.search(
                repository_id=repository_id,
                query=request.query,
                limit=request.top_k,
            )

            if not points:
                continue

            chunk_ids = [
                point.id
                for point in points
            ]

            rows = await (
                self.chunk_repository
                .get_chunks_by_ids(
                    chunk_ids
                )
            )

            #
            # Preserve Qdrant ranking.
            #
            chunk_map = {
                chunk.id: (chunk, file_path)
                for chunk, file_path in rows
            }

            for point in points:

                row = chunk_map.get(point.id)

                if row is None:
                    continue

                chunk, file_path = row

                results.append(

                    SearchResult(

                        chunk_id=chunk.id,

                        repository_id=repository_id,

                        document_id=chunk.document_id,

                        score=point.score,

                        retriever=RetrieverType.DENSE,

                        content=chunk.content,

                        file_path=file_path,

                        qualified_name=chunk.qualified_name,

                        chunk_type=chunk.chunk_type,

                        start_line=chunk.start_line,

                        end_line=chunk.end_line,

                    )

                )

        #
        # If multiple repositories are searched,
        # keep only the global top-k.
        #
        results.sort(
            key=lambda result: result.score,
            reverse=True,
        )

        return results[: request.top_k]