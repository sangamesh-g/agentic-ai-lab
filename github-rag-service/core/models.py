from sentence_transformers import (
    SentenceTransformer,CrossEncoder
)
from core.config import settings

async def load_embedding_model():

    return SentenceTransformer(
        settings.embedding_model
    )

async def load_cross_encoder_model():
    return CrossEncoder(
        settings.cross_encoder_model
    )