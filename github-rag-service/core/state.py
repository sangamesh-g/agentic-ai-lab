from qdrant_client import QdrantClient

class AppState:
    embedding_model: str|None = None
    qdrant: QdrantClient|None = None
    cross_encoder_model: str|None = None


state = AppState()
# A place to store runtime application state that is created after the application starts.

# even if it empty,Python allows adding attributes dynamically: