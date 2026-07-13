from qdrant_client import QdrantClient

from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    PointIdsList,
    Filter, FieldCondition, MatchAny
)

from domain.embeddings.collection import (
    get_collection_name,
)


class EmbeddingRepository:

    def __init__(
        self,
        client: QdrantClient,
    ):
        self.client = client

    async def collection_exists(
        self,
        repository_id: int,
    ) -> bool:

        name = get_collection_name(
            repository_id
        )

        collections = await self.client.get_collections()

        return any(
            collection.name == name
            for collection in collections.collections
        )

    async def create_collection(
        self,
        repository_id: int,
        vector_size: int,
    ):

        if await self.collection_exists(
            repository_id
        ):
            return

        await self.client.create_collection(
            collection_name=get_collection_name(
                repository_id
            ),
            vectors_config=VectorParams(
                size=vector_size,
                distance=Distance.COSINE,
            ),
        )

    async def delete_collection(
        self,
        repository_id: int,
    ):

        if not await self.collection_exists(
            repository_id
        ):
            return

        await self.client.delete_collection(
            collection_name=get_collection_name(
                repository_id
            )
        )

    async def upsert_points(
        self,
        repository_id: int,
        points: list[PointStruct],
    ):

        if not points:
            return

        await self.client.upsert(
            collection_name=get_collection_name(
                repository_id,
            ),
            points=points,
            wait=True,
        )

    async def delete_points(
        self,
        repository_id: int,
        point_ids: list[int],
    ):

        if not point_ids:
            return

        await self.client.delete(
            collection_name=get_collection_name(
                repository_id,
            ),
            points_selector=PointIdsList(
                points=point_ids,
            ),
            wait=True,
        )

    async def search(
        self,
        repository_id: int,
        query_vector: list[float],
        limit: int = 10,
        document_ids: list[int] | None = None,
    ) -> list[dict]:
        """
        Performs vector similarity search.

        Returns a list of dictionaries containing
        the metadata required by the DenseRetriever.
        """

        query_filter = None

        if document_ids:

            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="document_id",
                        match=MatchAny(
                            any=document_ids,
                        ),
                    )
                ]
            )

        response = await self.client.query_points(
            collection_name=get_collection_name(
                repository_id,
            ),
            query=query_vector,
            limit=limit,
            query_filter=query_filter,
        )

        return [
            {
                "chunk_id": payload["chunk_id"],
                "repository_id": payload["repository_id"],
                "document_id": payload["document_id"],
                "score": point.score,
                "file_path": payload["file_path"],
                "chunk_type": payload["chunk_type"],
                "qualified_name": payload.get(
                    "qualified_name"
                ),
                "start_line": payload["start_line"],
                "end_line": payload["end_line"],
            }
            for point in response.points
            for payload in [point.payload]
        ]

    async def delete_all_points(
        self,
        repository_id: int,
    ):

        if not await self.collection_exists(repository_id):
            return

        await self.client.delete(
            collection_name=get_collection_name(repository_id),
            points_selector=Filter(),   # delete all points
            wait=True,
        )