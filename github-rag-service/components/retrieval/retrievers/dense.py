from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
)
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

from components.retrieval.retrievers.base import BaseRetriever
from components.retrieval.schemas import (
    RetrievalRequest,
    RetrievalScores,
    SearchResult,
)
from domain.chunks.repository import ChunkRepository
from domain.embeddings.service import EmbeddingService
from utils.measure import measure_time


class DenseRetriever(BaseRetriever):

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        client: QdrantClient,
        embedding_model: SentenceTransformer,
    ):
        self._session_factory = session_factory
        self._client = client
        self._embedding_model = embedding_model

    @measure_time("DenseRetriever.retrieve")
    async def retrieve(
        self,
        request: RetrievalRequest,
    ) -> list[SearchResult]:

        async with self._session_factory() as db:

            embedding_service = EmbeddingService(
                db=db,
                client=self._client,
                embedding_model=self._embedding_model,
            )

            chunk_repository = ChunkRepository(db)

            hits = await embedding_service.search(
                repository_id=request.repository_id,
                query=request.query,
                limit=request.top_k,
            )

            if not hits:
                return []

            contents = await chunk_repository.get_chunk_contents(
                [hit["chunk_id"] for hit in hits]
            )

            results: list[SearchResult] = []

            for hit in hits:

                content = contents.get(hit["chunk_id"])

                if content is None:
                    continue

                results.append(
                    SearchResult(
                        chunk_id=hit["chunk_id"],
                        repository_id=hit["repository_id"],
                        document_id=hit["document_id"],
                        scores=RetrievalScores(
                            dense=float(hit["score"]),
                        ),
                        content=content,
                        file_path=hit["file_path"],
                        qualified_name=hit["qualified_name"],
                        chunk_type=hit["chunk_type"],
                        start_line=hit["start_line"],
                        end_line=hit["end_line"],
                    )
                )

            results.sort(
                key=lambda result: result.scores.dense,
                reverse=True,
            )

            return results[: request.top_k]