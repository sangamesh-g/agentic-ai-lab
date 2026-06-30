from sentence_transformers import (
    SentenceTransformer,
)
from core.config import settings

embedding_model = None

async def load_embedding_model():

    return SentenceTransformer(
        settings.embedding_model
    )