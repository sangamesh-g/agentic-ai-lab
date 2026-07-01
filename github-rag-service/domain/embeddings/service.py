from sentence_transformers import (
    SentenceTransformer,
)

from qdrant_client.models import (
    PointStruct,
)

from domain.embeddings.repository import (
    EmbeddingRepository,
)

from domain.chunks.repository import (
    ChunkRepository,
)


class EmbeddingService:

    def __init__(
        self,
        embedding_model: SentenceTransformer,
        embedding_repository: EmbeddingRepository,
        chunk_repository: ChunkRepository,
    ):

        self.embedding_model = (
            embedding_model
        )

        self.embedding_repository = (
            embedding_repository
        )

        self.chunk_repository = (
            chunk_repository
        )

    async def index_repository(
        self,
        repository_id: int,
    ):

        rows = (
            await self.chunk_repository
            .get_repository_chunks(
                repository_id
            )
        )

        if not rows:

            return 0

        texts = [
            chunk.content
            for chunk, _ in rows
        ]

        vectors = (
            self.embedding_model.encode(
                texts,
                batch_size=32,
                normalize_embeddings=True,
                convert_to_numpy=True,
            )
        )

        await self.embedding_repository\
            .create_collection(
                repository_id=repository_id,
                vector_size=vectors.shape[1],
            )

        points = []

        for (
            (chunk, file_path),
            vector,
        ) in zip(
            rows,
            vectors,
        ):

            points.append(
                PointStruct(
                    id=chunk.id,
                    vector=vector.tolist(),
                    payload={
                        "repository_id":
                            repository_id,

                        "document_id":
                            chunk.document_id,

                        "chunk_id":
                            chunk.id,

                        "file_path":
                            file_path,

                        "chunk_type":
                            chunk.chunk_type,

                        "symbol_name":
                            chunk.symbol_name,

                        "parent_qualified_name":
                            chunk.parent_qualified_name,

                        "start_line":
                            chunk.start_line,

                        "end_line":
                            chunk.end_line,
                    },
                )
            )

        await self.embedding_repository\
            .upsert_points(
                repository_id=repository_id,
                points=points,
            )

        return len(points)

    async def delete_repository_embeddings(
        self,
        repository_id: int,
    ):

        await self.embedding_repository\
            .delete_collection(
                repository_id
            )