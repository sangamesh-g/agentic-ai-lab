from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer
from Redis.asyncio import Redis
from core.ollama import AsyncOpenAI
from cross_encoder import CrossEncoder
from llm import LLMService

class AppState:
    embedding_model: SentenceTransformer|None = None
    qdrant: QdrantClient|None = None
    cross_encoder_model: CrossEncoder|None = None
    llm: LLMService|None = None
    redis: Redis|None = None



state = AppState()
# A place to store runtime application state that is created after the application starts.

# even if it empty,Python allows adding attributes dynamically: