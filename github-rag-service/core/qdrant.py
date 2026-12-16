from qdrant_client import AsyncQdrantClient

from core.config import settings


def create_qdrant_client():

    return AsyncQdrantClient(
        path=settings.qdrant_path,
    )


"""
client = AsyncQdrantClient(
    url="http://localhost:6333"
)
The client does not store anything. It simply sends HTTP requests to the Qdrant server.
"""

"""
client = AsyncQdrantClient(
    path="./qdrant_data"
)

Now there is no server.

The embeddings are stored directly in the folder you specify:
"""
