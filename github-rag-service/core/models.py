from pathlib import Path

from core.config import settings
from sentence_transformers import CrossEncoder, SentenceTransformer

MODEL_DIR = Path("models")


async def load_embedding_model():

    model = SentenceTransformer(str(MODEL_DIR / "all-MiniLM-L6-v2"))

    if model is not None:
        print("local model")
        return model

    return SentenceTransformer(settings.embedding_model)


async def load_cross_encoder_model():

    model = CrossEncoder(str(MODEL_DIR / "ms-marco-MiniLM-L-6-v2"))

    if model is not None:
        print("local model")
        return model

    return CrossEncoder(settings.cross_encoder_model)
