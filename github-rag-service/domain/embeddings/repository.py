from qdrant_client import QdrantClient

from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
)

from domain.embeddings.collection import (
    get_collection_name,
)


class EmbeddingRepository:

    def __init__(
        self,
        qdrant: QdrantClient,
    ):
        self.qdrant = qdrant

    async def create_collection(
        self,
        repository_id: int,
        vector_size: int,
    ):

        collection_name = get_collection_name(
            repository_id
        )

        collections = (
            self.qdrant.get_collections()
        )

        existing = {
            collection.name
            for collection in collections.collections
        }

        if collection_name in existing:
            return

        self.qdrant.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=vector_size,
                distance=Distance.COSINE,
            ),
        )

    async def delete_collection(
        self,
        repository_id: int,
    ):

        collection_name = get_collection_name(
            repository_id
        )

        collections = (
            self.qdrant.get_collections()
        )

        existing = {
            collection.name
            for collection in collections.collections
        }

        if collection_name not in existing:
            return

        self.qdrant.delete_collection(
            collection_name=collection_name,
        )

    async def upsert_points(
        self,
        repository_id: int,
        points: list[PointStruct],
    ):

        if not points:
            return

        collection_name = get_collection_name(
            repository_id
        )

        self.qdrant.upsert(
            collection_name=collection_name,
            wait=True,
            points=points,
        )