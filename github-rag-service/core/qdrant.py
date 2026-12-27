from core.config import settings
from qdrant_client import AsyncQdrantClient


def create_qdrant_client():
    if settings.qdrant_url:
        return AsyncQdrantClient(url=settings.qdrant_url)

    if settings.qdrant_path:
        return AsyncQdrantClient(path=settings.qdrant_path)

    raise ValueError("Set QDRANT_URL or QDRANT_PATH")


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
