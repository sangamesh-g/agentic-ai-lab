from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer,CrossEncoder
from core.llm import LLMService
from core.cache import Cache
class AppState:
    embedding_model: SentenceTransformer|None = None
    qdrant: QdrantClient|None = None
    cross_encoder_model: CrossEncoder|None = None
    llm: LLMService|None = None
    cache: Cache|None = None



state = AppState()
# A place to store runtime application state that is created after the application starts.

# even if it empty,Python allows adding attributes dynamically: